#pragma once
#include <QWidget>
// Only replace OBS video source and display plumbing. Use a real Qt top-level widget.
using OBSSource = void *;
struct obs_video_info { unsigned base_width = 1920, base_height = 1080; };
inline void obs_get_video_info(obs_video_info *) {}
inline unsigned obs_source_get_width(OBSSource) { return 1920; }
inline unsigned obs_source_get_height(OBSSource) { return 1080; }
class OBSProjector : public QWidget {
public:
    OBSSource GetSource() { return nullptr; }
    int GetMonitor() { return isFullScreen() ? 0 : -1; }
    void SetHideCursor() { setCursor(Qt::ArrowCursor); }
};
