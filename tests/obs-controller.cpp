// Run the OBS launch code with a copy of this executable acting as Chiaki.
#include <QCoreApplication>
#include <QFile>
#include <QTemporaryDir>
#include <QThread>
#include <QElapsedTimer>
#include <QDebug>

#define blog(level, ...) qWarning(__VA_ARGS__)
#include "ChiakiController.hpp"

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    if (argc > 1) {
        QFile result("result.txt");
        if (!result.open(QIODevice::WriteOnly))
            return 2;
        result.write(app.arguments().mid(1).join(' ').toUtf8() + "|" + qgetenv("SDL_XINPUT_ENABLED") +
                     "|" + qgetenv("SDL_GAMECONTROLLER_IGNORE_DEVICES_EXCEPT"));
        return 0;
    }
    QTemporaryDir temp(QDir::tempPath() + "/controller test XXXXXX");
    if (!temp.isValid())
        return 3;
    const auto child = temp.filePath("chiaki.exe");
    if (!QFile::copy(app.applicationFilePath(), child))
        return 4;
    qputenv("CHIAKI_CONTROLLER_EXE", child.toUtf8());
    qunsetenv("SDL_GAMECONTROLLER_IGNORE_DEVICES_EXCEPT");
    qputenv("SDL_XINPUT_ENABLED", "1");
    StartChiakiController();
    const QByteArray expected = "--controller-only --parent-pid " + QByteArray::number(app.applicationPid()) +
                                "|1|";
    QElapsedTimer elapsed;
    elapsed.start();
    while (elapsed.elapsed() < 10000) {
        QThread::msleep(100);
        QFile result(temp.filePath("result.txt"));
        if (result.open(QIODevice::ReadOnly) && result.readAll() == expected &&
            qgetenv("SDL_XINPUT_ENABLED") == "1")
            return 0;
    }
    return 5;
}
