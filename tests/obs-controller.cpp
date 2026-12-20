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
    // Run the same launch routine from an unpacked bundle with no launcher.
    if (qgetenv("CF_TEST_BUNDLE").isEmpty()) {
        QTemporaryDir temp(QDir::tempPath() + "/controller test XXXXXX");
        const auto exe = temp.filePath("OBS/bin/64bit/obs64.exe");
        if (!temp.isValid() || !QDir().mkpath(QFileInfo(exe).absolutePath()) ||
            !QFile::copy(app.applicationFilePath(), exe))
            return 3;
        qputenv("CF_TEST_BUNDLE", temp.path().toUtf8());
        return QProcess::execute(exe, QStringList{});
    }
    QDir root(QString::fromUtf8(qgetenv("CF_TEST_BUNDLE")));
    const QString child = root.filePath("Chiaki/chiaki-ng-Win/chiaki.exe");
    if (!QDir().mkpath(QFileInfo(child).absolutePath()) ||
        !QFile::copy(app.applicationFilePath(), child))
        return 4;
    QFile manifest(root.filePath("manifest.json"));
    auto writeManifest = [&](const QByteArray &digest) {
        if (!manifest.open(QIODevice::WriteOnly | QIODevice::Truncate))
            return false;
        const QByteArray json = R"({"format":"ChiakiForge/1","executables":{"Chiaki":")" + digest + R"("}})";
        const bool ok = manifest.write(json) == json.size();
        manifest.close();
        return ok;
    };
    // A stale standalone setting must never replace the bundled executable.
    qputenv("CHIAKI_CONTROLLER_EXE", "invalid.exe");
    const auto resultPath = QFileInfo(child).dir().filePath("result.txt");
    if (!writeManifest(QByteArray(64, '0')))
        return 6;
    StartChiakiController();
    QThread::msleep(700);
    if (QFileInfo::exists(resultPath))
        return 7;
    QFile binary(child);
    if (!binary.open(QIODevice::ReadOnly) ||
        !writeManifest(QCryptographicHash::hash(binary.readAll(), QCryptographicHash::Sha256).toHex()))
        return 8;
    binary.close();
    qunsetenv("SDL_GAMECONTROLLER_IGNORE_DEVICES_EXCEPT");
    qputenv("SDL_XINPUT_ENABLED", "1");
    StartChiakiController();
    const QByteArray expected = "--controller-only --parent-pid " + QByteArray::number(app.applicationPid()) +
                                "|1|";
    QElapsedTimer elapsed;
    elapsed.start();
    while (elapsed.elapsed() < 10000) {
        QThread::msleep(100);
        QFile result(resultPath);
        if (result.open(QIODevice::ReadOnly) && result.readAll() == expected &&
            qgetenv("SDL_XINPUT_ENABLED") == "1")
            return 0;
    }
    return 5;
}
