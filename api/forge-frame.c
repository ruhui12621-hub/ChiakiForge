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
OBS void gs_texrender_end(void*),gs_texrender_destroy(void*),gs_stagesurface_destroy(void*);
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
static void *tex,*stage;
static int phase;
static DWORD w,h,cap_w,cap_h;
static void clean(void){
    if(stage) gs_stagesurface_destroy(stage);
    if(tex) gs_texrender_destroy(tex);
    stage=tex=NULL; cap_w=cap_h=0; phase=0;
}
static bool ensure_surfaces(DWORD tw,DWORD th){
    if(tex && stage && cap_w==tw && cap_h==th) return true;
    clean();
    tex=gs_texrender_create(3,0); // GS_RGBA, GS_ZS_NONE
    stage=gs_stagesurface_create(tw,th,3);
    if(!tex || !stage){clean();return false;}
    cap_w=tw; cap_h=th;
    return true;
}
static void compute_target_size(DWORD sw,DWORD sh,DWORD *dw,DWORD *dh){
    *dw=sw; *dh=sh;
    const char *env=getenv("CHIAKIFORGE_VIDEO_MAX_WIDTH");
    if(!env || !*env) return;
    long maxw=strtol(env,NULL,10);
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
static void finish(DWORD error){
    mem->status=error;
    mem->width=error?0:w; mem->height=error?0:h;
    mem->timestamp=GetTickCount64();
    InterlockedIncrement(&mem->seq);
}
static void tick(void *arg,float dt){
    (void)arg;(void)dt;
    if(!phase){
        if(WaitForSingleObject(request,0)!=WAIT_OBJECT_0) return;
        InterlockedIncrement(&mem->seq);
        void *s=NULL;
        obs_enum_sources(select_source,&s);
        if(!s){finish(1);return;}
        DWORD sw=obs_source_get_width(s), sh=obs_source_get_height(s);
        if(!sw||!sh||sw>MAXW||sh>MAXH){obs_source_release(s);finish(2);return;}
        compute_target_size(sw,sh,&w,&h);
        obs_enter_graphics();
        if(ensure_surfaces(w,h) && gs_texrender_begin(tex,w,h)){
            _Alignas(16) float zero[4]={0};
            gs_clear(1,zero,0,0);
            gs_ortho(0,(float)sw,0,(float)sh,-100,100);
            gs_blend_state_push();gs_blend_function(1,0);
            obs_source_video_render(s);
            gs_blend_state_pop();
            gs_texrender_end(tex);
            phase=1;
        } else {clean();finish(3);}
        obs_leave_graphics();
        obs_source_release(s);
    } else if(phase==1){
        obs_enter_graphics();
        gs_stage_texture(stage,gs_texrender_get_texture(tex));
        obs_leave_graphics(); phase=2;
    } else {
        uint8_t *p=NULL; uint32_t stride=0;
        obs_enter_graphics();
        DWORD err=4;
        if(gs_stagesurface_map(stage,&p,&stride)){
            if(p && stride>=4*w){
                for(DWORD i=0;i<h;i++) memcpy(mem->rgba+4*w*i,p+stride*i,4*w);
                err=0;
            }
            gs_stagesurface_unmap(stage);
        }
        phase=0;
        obs_leave_graphics();finish(err);
    }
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

