// SPDX-License-Identifier: GPL-2.0-or-later
// Private, on-demand OBS 33 capture for a specific DirectShow game input.
// ABI declarations checked against obs-studio ae5b53a9 (x64).
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <sddl.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <stdlib.h>
#define EXPORT_CF __declspec(dllexport)
#define OBS __declspec(dllimport)
typedef void (*tick_fn)(void*,float);
OBS void obs_add_tick_callback(tick_fn,void*);
OBS void obs_remove_tick_callback(tick_fn,void*);
OBS void obs_enter_graphics(void);
OBS void obs_leave_graphics(void);
OBS void obs_enum_sources(bool (*)(void*,void*),void*);
OBS void *obs_source_get_ref(void*);
OBS void obs_source_release(void*);
OBS const char *obs_source_get_unversioned_id(void*);
OBS void *obs_source_get_settings(void*);
OBS const char *obs_data_get_string(void*,const char*);
OBS void obs_data_release(void*);
OBS uint32_t obs_source_get_width(void*),obs_source_get_height(void*);
OBS bool obs_source_showing(void*),obs_source_enabled(void*);
OBS void obs_source_video_render(void*);
OBS void *gs_texrender_create(int,int),*gs_stagesurface_create(uint32_t,uint32_t,int);
OBS bool gs_texrender_begin(void*,uint32_t,uint32_t);
OBS void gs_texrender_end(void*),gs_texrender_reset(void*),gs_texrender_destroy(void*),gs_stagesurface_destroy(void*);
OBS void *gs_texrender_get_texture(void*);
OBS void gs_clear(uint32_t,const void*,float,uint8_t);
OBS void gs_ortho(float,float,float,float,float,float);
OBS void gs_blend_state_push(void),gs_blend_state_pop(void),gs_blend_function(int,int);
OBS void gs_stage_texture(void*,void*);
OBS bool gs_stagesurface_map(void*,uint8_t**,uint32_t*);
OBS void gs_stagesurface_unmap(void*);
#define MAXW 3840
#define MAXH 2160
#define ROOT L"Local\\ChiakiForge.Video.1."
typedef struct {
    volatile LONG seq;
    DWORD status,width,height,pid,version;
    ULONGLONG timestamp;
    uint8_t rgba[MAXW*MAXH*4];
} Frame;
_Static_assert(offsetof(Frame,rgba)==32,"shared memory layout");
static HANDLE mapping,request;
static Frame *mem;
#define SLOTS 3
static void *tex[SLOTS],*stage[SLOTS];
static int slot_state[SLOTS]; // 0=free, 1=rendered, 2=staged
static DWORD cap_w,cap_h;
static int idle_ticks;
static void clean(void){
    for(int i=0;i<SLOTS;i++){
        if(stage[i]) gs_stagesurface_destroy(stage[i]);
        if(tex[i]) gs_texrender_destroy(tex[i]);
        stage[i]=tex[i]=NULL; slot_state[i]=0;
    }
    cap_w=cap_h=0; idle_ticks=0;
}
static bool ensure_surfaces(DWORD tw,DWORD th){
    if(tex[0] && stage[0] && cap_w==tw && cap_h==th) return true;
    clean();
    for(int i=0;i<SLOTS;i++){
        tex[i]=gs_texrender_create(3,0); // GS_RGBA, GS_ZS_NONE
        stage[i]=gs_stagesurface_create(tw,th,3);
        if(!tex[i] || !stage[i]){clean();return false;}
    }
    cap_w=tw; cap_h=th;
    return true;
}
static void compute_target_size(DWORD sw,DWORD sh,DWORD *dw,DWORD *dh){
    *dw=sw; *dh=sh;
    // Automatically GPU-downscale to 960px width (e.g. 960x540) for 60Hz low-latency AI/vision;
    // set CHIAKIFORGE_VIDEO_MAX_WIDTH=0 to opt into native full resolution.
    long maxw=960;
    const char *env=getenv("CHIAKIFORGE_VIDEO_MAX_WIDTH");
    if(env && *env) maxw=strtol(env,NULL,10);
    if(maxw>=320 && maxw<(long)sw){
        DWORD nw=(DWORD)maxw;
        DWORD nh=(DWORD)(((uint64_t)sh*nw+sw/2)/sw);
        if(nh>=180 && nh<=MAXH){*dw=nw; *dh=nh;}
    }
}
static bool select_source(void *arg,void *s){
    const char *id=obs_source_get_unversioned_id(s);
    if(!id || strcmp(id,"dshow_input") || !obs_source_showing(s) || !obs_source_enabled(s)) return true;
    void *data=obs_source_get_settings(s);
    if(!data) return true;
    const char *dev=obs_data_get_string(data,"video_device_id");
    const char *model=getenv("CHIAKIFORGE_VIDEO_DEVICE");
    if(!model || !*model) model="UGREEN 95348";
    size_t n=strlen(model);
    bool ok=dev && !strncmp(dev,model,n) && dev[n]==':';
    obs_data_release(data);
    if(!ok) return true;
    *(void**)arg=obs_source_get_ref(s);
    return false;
}
static void publish_error(DWORD error){
    InterlockedIncrement(&mem->seq);
    mem->status=error; mem->width=0; mem->height=0;
    mem->timestamp=GetTickCount64();
    InterlockedIncrement(&mem->seq);
}
static void tick(void *arg,float dt){
    (void)arg;(void)dt;
    bool req=(WaitForSingleObject(request,0)==WAIT_OBJECT_0);
    if(req) idle_ticks=0;
    else if(idle_ticks<6) idle_ticks++;

    int idx_staged=-1, idx_rendered=-1, idx_free=-1;
    for(int i=0;i<SLOTS;i++){
        if(slot_state[i]==2 && idx_staged<0) idx_staged=i;
        else if(slot_state[i]==1 && idx_rendered<0) idx_rendered=i;
        else if(slot_state[i]==0 && idx_free<0) idx_free=i;
    }
    bool active=(req || idle_ticks<6);
    if(!active && idx_staged<0 && idx_rendered<0) return;

    obs_enter_graphics();
    // 1. Read back oldest staged slot (0 GPU stall: rendered 2 ticks ago)
    if(idx_staged>=0){
        uint8_t *p=NULL; uint32_t stride=0;
        DWORD err=4;
        InterlockedIncrement(&mem->seq); // odd = writing
        if(gs_stagesurface_map(stage[idx_staged],&p,&stride)){
            if(p && stride>=4*cap_w){
                for(DWORD i=0;i<cap_h;i++) memcpy(mem->rgba+4*cap_w*i,p+stride*i,4*cap_w);
                err=0;
            }
            gs_stagesurface_unmap(stage[idx_staged]);
        }
        mem->status=err;
        mem->width=err?0:cap_w; mem->height=err?0:cap_h;
        mem->timestamp=GetTickCount64();
        InterlockedIncrement(&mem->seq); // even = ready
        slot_state[idx_staged]=0;
        if(idx_free<0) idx_free=idx_staged;
    }
    // 2. Stage previously rendered slot
    if(idx_rendered>=0){
        gs_stage_texture(stage[idx_rendered],gs_texrender_get_texture(tex[idx_rendered]));
        slot_state[idx_rendered]=2;
    }
    // 3. Render new frame into free slot while requests are active (60 Hz steady-state!)
    if(active && idx_free>=0){
        void *s=NULL;
        obs_enum_sources(select_source,&s);
        if(!s){
            if(req) publish_error(1);
        } else {
            DWORD sw=obs_source_get_width(s), sh=obs_source_get_height(s);
            if(!sw||!sh||sw>MAXW||sh>MAXH){
                if(req) publish_error(2);
            } else {
                DWORD tw,th;
                compute_target_size(sw,sh,&tw,&th);
                if(ensure_surfaces(tw,th)){
                    gs_texrender_reset(tex[idx_free]);
                }
                if(tex[idx_free] && gs_texrender_begin(tex[idx_free],tw,th)){
                    _Alignas(16) float zero[4]={0};
                    gs_clear(1,zero,0,0);
                    gs_ortho(0,(float)sw,0,(float)sh,-100,100);
                    gs_blend_state_push();gs_blend_function(1,0);
                    obs_source_video_render(s);
                    gs_blend_state_pop();
                    gs_texrender_end(tex[idx_free]);
                    slot_state[idx_free]=1;
                } else {
                    clean();
                    if(req) publish_error(3);
                }
            }
            obs_source_release(s);
        }
    }
    obs_leave_graphics();
}
EXPORT_CF void obs_module_set_pointer(void *m){(void)m;}
EXPORT_CF uint32_t obs_module_ver(void){return (33u<<24)|1;}
static void cleanup(void){
    if(mem) UnmapViewOfFile(mem);
    if(mapping) CloseHandle(mapping);
    if(request) CloseHandle(request);
    mem=NULL; mapping=request=NULL;
}
EXPORT_CF bool obs_module_load(void){
    SECURITY_ATTRIBUTES sa={sizeof(sa),NULL,FALSE};
    if(!ConvertStringSecurityDescriptorToSecurityDescriptorW(L"D:P(A;;GA;;;OW)",SDDL_REVISION_1,&sa.lpSecurityDescriptor,NULL)) return false;
    mapping=CreateFileMappingW(INVALID_HANDLE_VALUE,&sa,PAGE_READWRITE,0,sizeof(Frame),ROOT L"Frame");
    bool ok=mapping && GetLastError()!=ERROR_ALREADY_EXISTS;
    if(ok){
        request=CreateEventW(&sa,FALSE,FALSE,ROOT L"Request");
        ok=request && GetLastError()!=ERROR_ALREADY_EXISTS;
    }
    LocalFree(sa.lpSecurityDescriptor);
    if(ok) mem=MapViewOfFile(mapping,FILE_MAP_WRITE,0,0,sizeof(Frame));
    if(!mem){cleanup();return false;}
    mem->pid=GetCurrentProcessId();mem->version=1;
    obs_add_tick_callback(tick,NULL);
    return true;
}
EXPORT_CF void obs_module_unload(void){
    if(!mem) return;
    obs_remove_tick_callback(tick,NULL);
    obs_enter_graphics();clean();obs_leave_graphics();
    cleanup();
}

