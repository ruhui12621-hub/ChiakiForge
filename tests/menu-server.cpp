#include <QCoreApplication>
#include "menuapi.h"
#include <cstdio>
int main(int argc,char**argv) {
 QCoreApplication a(argc,argv);
 MenuApi api([&]{return !QFile::exists("offline");},[](uint32_t n){printf("%u\n",n);fflush(stdout);});
 if(!api.start("mock.endpoint")) return 2;
 QTimer::singleShot(30000,&a,&QCoreApplication::quit);
 return a.exec();
}

