#include <QCoreApplication>
#include "menuapi.h"
#include <cstdio>
int main(int argc,char**argv) {
 QCoreApplication a(argc,argv);
 MenuApi api([&]{return !QFile::exists("offline");},[](ChiakiControllerState state){
 if(state.left_x || state.r2_state || state.l2_state)
     printf("%d %u %u\n",state.left_x,state.r2_state,state.l2_state);
 else printf("%u\n",state.buttons);
 fflush(stdout);});
 if(!api.start("mock.endpoint")) return 2;
 QTimer::singleShot(30000,&a,&QCoreApplication::quit);
 return a.exec();
}

