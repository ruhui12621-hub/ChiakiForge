#include <QApplication>
#include <QTest>
#include "ProjectorControls.hpp"
#include <projectorinput.h>
#define REQUIRE(x) do { if (!(x)) qFatal("Failed at %d: %s", __LINE__, #x); } while(false)

int main(int argc, char **argv)
{
    QApplication app(argc, argv);
    ChiakiControllerState state;
    chiaki_controller_state_set_idle(&state);
    OBSProjector view;
    new ProjectorControls(&view);
    auto *bar = static_cast<ProjectorBar *>(view.findChild<QWidget *>());
    REQUIRE(bar);
    view.show();
    ProjectorInput *receiver = new ProjectorInput(nullptr, state, 1919, 1079, []{});
    QTest::qWait(1200);
    REQUIRE(!view.hasMouseTracking() && !bar->isVisible());
    const auto mouse = [&](QEvent::Type kind, QPoint pt, bool down) {
        QMouseEvent event(kind, QPointF(pt), QPointF(view.mapToGlobal(pt)),
            kind == QEvent::MouseMove ? Qt::NoButton : Qt::LeftButton,
            down ? Qt::LeftButton : Qt::NoButton, Qt::NoModifier);
        QApplication::sendEvent(&view, &event);
        QTest::qWait(90);
    };
    view.showFullScreen();
    QTest::qWait(1600);
    REQUIRE(view.hasMouseTracking());
    const QPoint center(view.width()/2, view.height()/2);
    mouse(QEvent::MouseMove, center, false);
    REQUIRE(bar->isVisible() && view.cursor().shape() == Qt::ArrowCursor);
    uint32_t masks[] = {CHIAKI_CONTROLLER_BUTTON_SHARE, CHIAKI_CONTROLLER_BUTTON_PS,
                        CHIAKI_CONTROLLER_BUTTON_TOUCHPAD, CHIAKI_CONTROLLER_BUTTON_OPTIONS};
    for (int i=0; i<4; ++i) {
        QPoint pt = view.mapFromGlobal(bar->mapToGlobal(bar->button(i).center()));
        mouse(QEvent::MouseButtonPress, pt, true);
        REQUIRE(state.buttons == masks[i] && state.touches[0].id < 0);
        if (i == 1) {
            QTest::qWait(1600);
            REQUIRE(state.buttons == masks[i]);
        }
        mouse(QEvent::MouseButtonRelease, center, false);
        REQUIRE(!state.buttons);
    }
    mouse(QEvent::MouseButtonPress, center, true);
    REQUIRE(state.touches[0].id >= 0 && qAbs(int(state.touches[0].x)-960) <= 1);
    mouse(QEvent::MouseMove, center + QPoint(100, 0), true);
    REQUIRE(state.touches[0].x > 960);
    mouse(QEvent::MouseButtonRelease, center, false);
    REQUIRE(state.touches[0].id < 0);
    QTest::qWait(3500);
    REQUIRE(!bar->isVisible() && view.cursor().shape() == Qt::BlankCursor);
    mouse(QEvent::MouseButtonPress, center, true);
    REQUIRE(state.touches[0].id >= 0);
    view.showNormal();
    QTest::qWait(400);
    REQUIRE(!view.hasMouseTracking() && !bar->isVisible() && state.touches[0].id < 0);
    view.showFullScreen();
    QTest::qWait(1400);
    REQUIRE(view.hasMouseTracking());
    delete receiver;
    QTest::qWait(350);
    REQUIRE(!view.hasMouseTracking() && !bar->isVisible());
    receiver = new ProjectorInput(nullptr, state, 1919, 1079, []{});
    QTest::qWait(1800);
    REQUIRE(view.hasMouseTracking());
    mouse(QEvent::MouseMove, center, false);
    REQUIRE(bar->isVisible());
    delete receiver;
    qInfo("PASS: windowed bypass, controls, hold, drag, inactivity, teardown, reconnect");
}
