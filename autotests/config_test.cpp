/*
    SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

#include "buildtype.h"
#include "configsync.h"
#include "placement.h"
#include "resolution.h"
#include "resolutionchoice.h"
#include "settingcontrols.h"
#include "sliderfield.h"
#include "upscale_config.h"

#include "settings_fixture.h"

#if __has_include("buildinfo.h")
#include "buildinfo.h"
#endif

#include <KConfigGroup>
#include <KPluginMetaData>
#include <KSharedConfig>

#include <QCheckBox>
#include <QComboBox>
#include <QDBusConnection>
#include <QDoubleSpinBox>
#include <QLabel>
#include <QListWidget>
#include <QPushButton>
#include <QRegularExpression>
#include <QScreen>
#include <QSlider>
#include <QSpinBox>
#include <QTest>

// This service only exists on the private bus started by main(). Real KWin
// must never receive configuration or refresh calls from these tests.
class TestEffects : public QObject
{
    Q_OBJECT
    Q_CLASSINFO("D-Bus Interface", "org.kde.kwin.Effects")

public:
    QString information;

public Q_SLOTS:
    QString supportInformation(const QString &effect)
    {
        return effect == QStringLiteral("upscale") ? information : QString();
    }
};

class UpscaleConfigTest : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    void presetsAndKeyboard();
    void snapsToKnownResolutions();
    void saveAndRestore();
    void displayDefaults();
    void proxyRestartStatus();
    void installedBuildVersion();
    void longSummaryKeepsItsLines();
};

void UpscaleConfigTest::proxyRestartStatus()
{
    const QByteArray previous = qgetenv("UPSCALE_X11_SESSION_ROUTED");
    qputenv("UPSCALE_X11_SESSION_ROUTED", "1");
    QWidget host;
    KWin::UpscaleEffectConfig module(&host, KPluginMetaData());
    QCheckBox *control = module.widget()->findChild<QCheckBox *>(QStringLiteral("x11Proxy"));
    QLabel *status = module.widget()->findChild<QLabel *>(QStringLiteral("x11ProxyStatus"));
    QVERIFY(control);
    QVERIFY(status);
    control->setChecked(false);
    QVERIFY(status->text().contains(QStringLiteral("Log out required")));
    QVERIFY(status->text().contains(QStringLiteral("keep using it until then")));
    module.save();
    module.load();
    QVERIFY(!control->isChecked());
    QVERIFY(status->text().contains(QStringLiteral("Log out required")));
    qputenv("UPSCALE_X11_SESSION_ROUTED", "0");
    module.load();
    QVERIFY(status->text().contains(QStringLiteral("without the proxy")));
    control->setChecked(true);
    QVERIFY(status->text().contains(QStringLiteral("Log out required")));
    module.save();
    if (previous.isNull()) {
        qunsetenv("UPSCALE_X11_SESSION_ROUTED");
    } else {
        qputenv("UPSCALE_X11_SESSION_ROUTED", previous);
    }
}

void UpscaleConfigTest::presetsAndKeyboard()
{
    // KCModule's outer layout belongs to the hosting widget.
    QWidget host;
    KWin::UpscaleEffectConfig module(&host, KPluginMetaData());
    module.defaults();
    QComboBox *preset = module.widget()->findChild<QComboBox *>(QStringLiteral("preset"));
    QSlider *percentage = module.widget()->findChild<QSlider *>(QStringLiteral("percentage"));
    QLabel *preview = module.widget()->findChild<QLabel *>(QStringLiteral("preview"));
    QVERIFY(preset);
    QVERIFY(percentage);
    QVERIFY(preview);
    // Quality by default. There is no Automatic any more: what it meant was
    // "nobody chose", which a profile now says by storing nothing, and the
    // global default has to be a real reduction or a fresh install would
    // leave the games it ships profiles for at their full resolution.
    QCOMPARE(preset->currentIndex(), 2);
    // The threshold is stored as a pixel count and offered as a resolution,
    // because nobody setting one is thinking of 2073600.
    QComboBox *minimum = module.widget()->findChild<QComboBox *>(QStringLiteral("minimumPixels"));
    QVERIFY(minimum);
    QCOMPARE(KWin::upscaleResolutionPixels(minimum, -1), 2073600);
    QVERIFY2(minimum->currentText().contains(QStringLiteral("1920 × 1080")), qPrintable(minimum->currentText()));
    QVERIFY2(minimum->itemData(0).toInt() == 0, "the first entry is every output");
    minimum->setCurrentIndex(0);
    // Native is the preset that asks for nothing, and says what that means.
    preset->setCurrentIndex(0);
    QVERIFY2(preview->text().contains(QStringLiteral("full resolution")), qPrintable(preview->text()));
    preset->setCurrentIndex(2);
    // In basis points: Quality is two thirds, 66.67 %, which a whole percent
    // could not say. The field beside the slider shows it as a percentage.
    QCOMPARE(percentage->value(), 6667);
    auto *value = module.widget()->findChild<QDoubleSpinBox *>(QStringLiteral("percentageValue"));
    QVERIFY(value);
    QCOMPARE(value->value(), 66.67);
    // One line per screen, saying what a game renders at there.
    const QScreen *screen = QGuiApplication::screens().constFirst();
    const QSize output = screen->geometry().size() * screen->devicePixelRatio();
    QVERIFY2(preview->text().contains(QStringLiteral("renders at %1 × %2").arg(qRound(output.width() / 1.5)).arg(qRound(output.height() / 1.5))),
             qPrintable(preview->text()));
    QTest::keyClick(percentage, Qt::Key_Right);
    // Moving the slider off a preset's exact ratio is choosing Custom, and a
    // step lands on a whole percent.
    QCOMPARE(preset->currentIndex(), 5);
    QCOMPARE(percentage->value(), 6800);
    QCOMPARE(value->value(), 68.0);
    // Typed, the value is exact.
    value->setValue(72.35);
    QCOMPARE(percentage->value(), 7235);
    percentage->setValue(5000);
    QTest::keyClick(percentage, Qt::Key_Left);
    QCOMPARE(percentage->value(), 5000);
    percentage->setValue(10000);
    QTest::keyClick(percentage, Qt::Key_Right);
    QCOMPARE(percentage->value(), 10000);
}

// The slider stops at the scales that render a resolution people know, on
// the largest screen, and moves in whole percents between them.
void UpscaleConfigTest::snapsToKnownResolutions()
{
    const QList<int> scales = KWin::upscaleSnapScales(QSize(3840, 2160));
    for (const int scale : {5000, 5333, 6667, 7500, 8333, 10000}) {
        QVERIFY2(scales.contains(scale), qPrintable(QString::number(scale)));
    }
    QCOMPARE(KWin::desiredResolution({3840, 2160}, KWin::ResolutionPreset::Custom, 6667), (KWin::UpscaleSize{2560, 1440}));
    QWidget parent;
    auto *slider = new QSlider(Qt::Horizontal, &parent);
    slider->setRange(5000, 10000);
    slider->setSingleStep(100);
    auto *field = new KWin::UpscaleSliderField(slider, &parent, 100);
    field->setSnapPoints(scales, 100);
    slider->setValue(6600);
    QTest::keyClick(slider, Qt::Key_Right);
    QCOMPARE(slider->value(), 6667);
    QCOMPARE(field->field()->value(), 66.67);
    QTest::keyClick(slider, Qt::Key_Right);
    QCOMPARE(slider->value(), 6800);
    // Typing is never snapped.
    field->field()->setValue(66.5);
    QCOMPARE(slider->value(), 6650);
}

void UpscaleConfigTest::saveAndRestore()
{
    QWidget host;
    KWin::UpscaleEffectConfig module(&host, KPluginMetaData());
    module.defaults();
    QComboBox *preset = module.widget()->findChild<QComboBox *>(QStringLiteral("preset"));
    QSlider *percentage = module.widget()->findChild<QSlider *>(QStringLiteral("percentage"));
    QCheckBox *sharpening = module.widget()->findChild<QCheckBox *>(QStringLiteral("sharpening"));
    QSlider *strength = module.widget()->findChild<QSlider *>(QStringLiteral("strength"));
    QComboBox *geometry = module.widget()->findChild<QComboBox *>(QStringLiteral("geometry"));
    QComboBox *filter = module.widget()->findChild<QComboBox *>(QStringLiteral("filter"));
    QVERIFY(preset && percentage && sharpening && strength && geometry && filter);
    QVERIFY(!sharpening->isChecked());
    // Fitted and FSR, as before the choice existed.
    QCOMPARE(geometry->currentText(), KWin::upscaleSettingChoiceLabel(KWin::UpscaleSetting::Geometry, 0));
    QCOMPARE(filter->currentText(), KWin::upscaleSettingChoiceLabel(KWin::UpscaleSetting::Filter, 0));
    // Editable while sharpening is off: it is the strength a game that
    // sharpens takes from here.
    QVERIFY(strength->isEnabled());
    percentage->setValue(7300);
    QComboBox *minimum = module.widget()->findChild<QComboBox *>(QStringLiteral("minimumPixels"));
    QVERIFY(minimum);
    // Typed the way a person writes it, with the x on their keyboard.
    minimum->setCurrentText(QStringLiteral("2560x1440"));
    QCOMPARE(KWin::upscaleResolutionPixels(minimum, -1), 3686400);
    sharpening->setChecked(true);
    strength->setValue(0);
    geometry->setCurrentIndex(int(KWin::UpscaleGeometry::Integer));
    filter->setCurrentIndex(int(KWin::UpscaleFilter::Nearest));
    module.save();
    const KConfigGroup saved(KSharedConfig::openConfig(QStringLiteral("kwinrc")), QStringLiteral("Effect-upscale"));
    // Written under its current name. The old Preset key numbered the same
    // presets one higher, so storing under it would have been misread.
    QCOMPARE(saved.readEntry("Resolution", -1), 5);
    QVERIFY(!saved.hasKey("Preset"));
    QCOMPARE(saved.readEntry("Percentage", -1), 73);
    QCOMPARE(saved.readEntry("MinimumPixels", -1), 3686400);
    QCOMPARE(saved.readEntry("Strength", -1), 0);
    QCOMPARE(saved.readEntry("Sharpening", false), true);
    QCOMPARE(saved.readEntry("Geometry", -1), 1);
    QCOMPARE(saved.readEntry("Filter", -1), 1);
    module.defaults();
    QCOMPARE(geometry->currentIndex(), 0);
    QCOMPARE(filter->currentIndex(), 0);
    // The default is Quality, index 2, not the first entry: see presetsAndKeyboard.
    QCOMPARE(preset->currentIndex(), 2);
    QVERIFY(!sharpening->isChecked());
    module.load();
    QCOMPARE(KWin::upscaleResolutionPixels(minimum, -1), 3686400);
    // Custom, which is the last of six presets now that Automatic is gone.
    QCOMPARE(preset->currentIndex(), 5);
    QCOMPARE(percentage->value(), 7300);
    QVERIFY(sharpening->isChecked());
    QVERIFY(strength->isEnabled());
    QCOMPARE(strength->value(), 0);
    QCOMPARE(geometry->currentIndex(), int(KWin::UpscaleGeometry::Integer));
    QCOMPARE(filter->currentIndex(), int(KWin::UpscaleFilter::Nearest));
}

void UpscaleConfigTest::displayDefaults()
{
    QWidget host;
    KWin::UpscaleEffectConfig module(&host, KPluginMetaData());
    module.defaults();
    QCheckBox *detection = module.widget()->findChild<QCheckBox *>(QStringLiteral("osdDetection"));
    QCheckBox *statistics = module.widget()->findChild<QCheckBox *>(QStringLiteral("osdStatistics"));
    QCheckBox *developer = module.widget()->findChild<QCheckBox *>(QStringLiteral("osdDeveloper"));
    QSpinBox *timeout = module.widget()->findChild<QSpinBox *>(QStringLiteral("osdTimeout"));
    QComboBox *announcementPosition = module.widget()->findChild<QComboBox *>(QStringLiteral("osdAnnouncementPosition"));
    QComboBox *position = module.widget()->findChild<QComboBox *>(QStringLiteral("osdStatisticsPosition"));
    QComboBox *developerPosition = module.widget()->findChild<QComboBox *>(QStringLiteral("osdDeveloperPosition"));
    QLabel *build = module.widget()->findChild<QLabel *>(QStringLiteral("build"));
    QVERIFY(build);
    // Built without the generated identity, as an upstream copy inside KWin
    // would be, the page still says something rather than showing a blank row.
    QVERIFY(!build->text().isEmpty());
    QVERIFY2(!module.widget()->findChild<QCheckBox *>(QStringLiteral("osd")),
             "the settings page still offers a switch above the four displays");
    QVERIFY(detection);
    QVERIFY(statistics);
    QVERIFY(developer);
    QVERIFY(timeout);
    QVERIFY(announcementPosition);
    QVERIFY(position);
    QVERIFY(developerPosition);
    // The announcement is on in both build types; the persistent views follow
    // the build configuration of this binary and nothing else.
    QVERIFY(detection->isChecked());
    QCOMPARE(timeout->value(), 5);
    QCOMPARE(statistics->isChecked(), KWin::upscaleDebugBuild);
    QCOMPARE(developer->isChecked(), KWin::upscaleDebugBuild);
    // Each display is its own switch now: nothing above them can grey one
    // out, so a mode stays available whatever the other three are set to.
    QVERIFY(statistics->isEnabled());
    QVERIFY(developer->isEnabled());
    // Each display starts in its own corner, leaving the fourth free for the
    // interactive panel. A corner stays editable while its display is off: it
    // is the corner a game that switches the display on takes from here.
    QCOMPARE(announcementPosition->currentIndex(), int(KWin::UpscaleCorner::TopLeft));
    QCOMPARE(position->currentIndex(), int(KWin::UpscaleCorner::TopRight));
    QCOMPARE(developerPosition->currentIndex(), int(KWin::UpscaleCorner::BottomRight));
    statistics->setChecked(false);
    QVERIFY(position->isEnabled());
    statistics->setChecked(true);

    // Choosing a corner another display holds moves that display to the next
    // free one. The announcement takes the heads-up's corner; the heads-up
    // steps on to the free corner rather than swapping into the vacated one.
    announcementPosition->setCurrentIndex(int(KWin::UpscaleCorner::TopRight));
    QCOMPARE(announcementPosition->currentIndex(), int(KWin::UpscaleCorner::TopRight));
    QCOMPARE(position->currentIndex(), int(KWin::UpscaleCorner::BottomLeft));
    QCOMPARE(developerPosition->currentIndex(), int(KWin::UpscaleCorner::BottomRight));

    // Whatever is chosen, the three never name the same corner.
    for (int corner = 0; corner < KWin::upscaleCornerCount; ++corner) {
        developerPosition->setCurrentIndex(corner);
        QCOMPARE(developerPosition->currentIndex(), corner);
        QVERIFY2(announcementPosition->currentIndex() != position->currentIndex()
                     && position->currentIndex() != developerPosition->currentIndex()
                     && announcementPosition->currentIndex() != developerPosition->currentIndex(),
                 "two displays were left holding the same corner");
    }
    statistics->setChecked(true);
    QVERIFY(position->isEnabled());

    const auto stored = []() {
        return KConfigGroup(KSharedConfig::openConfig(QStringLiteral("kwinrc")), QStringLiteral("Effect-upscale"));
    };
    // An explicit choice against the build default is kept as an override, so
    // it survives a later build of the other type.
    developer->setChecked(!KWin::upscaleDebugBuild);
    module.save();
    QCOMPARE(stored().readEntry("OsdDeveloper", KWin::upscaleDebugBuild), !KWin::upscaleDebugBuild);
    module.load();
    QCOMPARE(developer->isChecked(), !KWin::upscaleDebugBuild);
    // Choosing what this build defaults to writes no override at all, rather
    // than freezing this build's inferred default into the configuration.
    developer->setChecked(KWin::upscaleDebugBuild);
    module.save();
    QVERIFY(!stored().hasKey("OsdDeveloper"));
    // A chosen corner is stored and read back as the corner, not as a number
    // that happens to survive: the page is what a person sets it with.
    position->setCurrentIndex(int(KWin::UpscaleCorner::BottomLeft));
    QVERIFY(module.needsSave());
    module.save();
    QCOMPARE(stored().readEntry("OsdStatisticsPosition", -1), int(KWin::UpscaleCorner::BottomLeft));
    module.load();
    QCOMPARE(position->currentIndex(), int(KWin::UpscaleCorner::BottomLeft));
    module.defaults();
    QCOMPARE(position->currentIndex(), int(KWin::UpscaleCorner::TopRight));
    module.save();

    // The previous release's single corner placed its statistics. The page
    // reads it as the effect does, the statistics taking it and the message
    // moving on as dragging would move it, and Apply replaces it with the new
    // keys.
    {
        KConfigGroup group = stored();
        group.writeEntry("OsdPosition", int(KWin::UpscaleCorner::TopLeft));
        group.writeEntry("Preset", 5);
        group.writeEntry("UnknownApplications", true);
        KWin::upscaleSyncConfig(group);
    }
    module.load();
    QCOMPARE(position->currentIndex(), int(KWin::UpscaleCorner::TopLeft));
    QCOMPARE(announcementPosition->currentIndex(), int(KWin::UpscaleCorner::TopRight));
    QCOMPARE(developerPosition->currentIndex(), int(KWin::UpscaleCorner::BottomRight));
    auto *preset = module.widget()->findChild<QComboBox *>(QStringLiteral("preset"));
    auto *list = module.widget()->findChild<QListWidget *>(QStringLiteral("applicationList"));
    QVERIFY(preset && list);
    QCOMPARE(preset->currentIndex(), int(KWin::ResolutionPreset::Performance));
    QCOMPARE(list->item(0)->checkState(), Qt::Checked);
    // Defaults shows the defaults although the old keys are still stored;
    // read again, they would bring back what it reset.
    module.defaults();
    QCOMPARE(position->currentIndex(), int(KWin::UpscaleCorner::TopRight));
    QCOMPARE(preset->currentIndex(), int(KWin::ResolutionPreset::Quality));
    QCOMPARE(list->item(0)->checkState(), Qt::Unchecked);
    module.load();
    QCOMPARE(position->currentIndex(), int(KWin::UpscaleCorner::TopLeft));
    module.save();
    QVERIFY(!stored().hasKey("OsdPosition"));
    QCOMPARE(stored().readEntry("OsdStatisticsPosition", -1), int(KWin::UpscaleCorner::TopLeft));
    QCOMPARE(stored().readEntry("OsdAnnouncementPosition", -1), int(KWin::UpscaleCorner::TopRight));
    module.defaults();
    module.save();

    // Which windows the displays describe is not a build-type default: a
    // Debug build has no more reason to draw over a browser at full screen
    // than a release has. Switching it on is stored, and switching it off
    // again leaves no entry behind.
    QCheckBox *every = module.widget()->findChild<QCheckBox *>(QStringLiteral("osdEveryFullScreen"));
    QVERIFY(every);
    QVERIFY(!every->isChecked());
    every->setChecked(true);
    QVERIFY(module.needsSave());
    module.save();
    QVERIFY(stored().readEntry("OsdEveryFullScreen", false));
    module.load();
    QVERIFY(every->isChecked());
    every->setChecked(false);
    module.save();
    QVERIFY(!stored().hasKey("OsdEveryFullScreen"));
}

void UpscaleConfigTest::installedBuildVersion()
{
    QWidget host;
    KWin::UpscaleEffectConfig module(&host, KPluginMetaData());
    const QLabel *build = module.widget()->findChild<QLabel *>(QStringLiteral("build"));
    QVERIFY(build);
#if __has_include("buildinfo.h")
    // The version exactly as this repository's version rule names the build,
    // and nothing else: the full record belongs to the log and the developer
    // view, not to the settings page.
    QCOMPARE(build->text(), KWin::UpscaleBuildInfo::version());
    QVERIFY(QRegularExpression(QStringLiteral("^[0-9]+\\.[0-9]+\\.[0-9]+")).match(build->text()).hasMatch());
    // The record the log gets names every field, labelled, the whole commit
    // among them; the line the screen shows carries it abbreviated.
    const QString record = KWin::UpscaleBuildInfo::record().join(QLatin1Char('\n'));
    for (const auto label : {"Branch: ", "Tag: ", "Commit: ", "Built: ", "Qt: ", "Project: ", "License: GPL-2.0-or-later", "Third-party notices: "}) {
        QVERIFY2(record.contains(QLatin1String(label)), qPrintable(record));
    }
    if (!KWin::UpscaleBuildInfo::commit().isEmpty()) {
        QCOMPARE(KWin::UpscaleBuildInfo::commit().size(), 40);
        QVERIFY2(record.contains(KWin::UpscaleBuildInfo::commit()), qPrintable(record));
        QVERIFY2(KWin::UpscaleBuildInfo::describe().contains(KWin::UpscaleBuildInfo::commit().left(10)), qPrintable(KWin::UpscaleBuildInfo::describe()));
    }
#else
    QCOMPARE(build->text(), QStringLiteral("Unknown"));
#endif
    // The author comes from the effect's metadata, found by plugin ID beside
    // this test in the build tree, and is not repeated in the page's code.
    const QLabel *author = module.widget()->findChild<QLabel *>(QStringLiteral("author"));
    QVERIFY2(author, "no author row: the effect's metadata was not found");
    QCOMPARE(author->text(), QStringLiteral("Jens Köhler"));
    // Nothing reports the running effect any more.
    QVERIFY(!module.widget()->findChild<QLabel *>(QStringLiteral("status")));
    QVERIFY(!module.widget()->findChild<QPushButton *>(QStringLiteral("refreshStatus")));
}

void UpscaleConfigTest::longSummaryKeepsItsLines()
{
    // A Spanish session on Debian showed "Lista predeterminada, actualizada con
    // cada" and lost "versión." on 2026-10-03: beside the list's four buttons
    // the label wrapped to three lines in a row only two lines high.
    QWidget host;
    KWin::UpscaleEffectConfig module(&host, KPluginMetaData());
    auto *summary = module.widget()->findChild<QLabel *>(QStringLiteral("applicationSummary"));
    QVERIFY(summary);
    summary->setText(QStringLiteral("Lista predeterminada, actualizada con cada versión."));
    QWidget *window = summary->window();
    window->show();
    QVERIFY(QTest::qWaitForWindowExposed(window));
    const int narrowest = window->minimumSizeHint().width();
    for (int width = narrowest; width <= narrowest + 600; width += 25) {
        window->resize(width, window->heightForWidth(width) > 0 ? window->heightForWidth(width) : window->sizeHint().height());
        QCoreApplication::processEvents();
        QVERIFY2(summary->height() >= summary->heightForWidth(summary->width()),
                 qPrintable(QStringLiteral("%1 wide: %2 of %3").arg(width).arg(summary->height()).arg(summary->heightForWidth(summary->width()))));
    }
}

int main(int argc, char **argv)
{
    return runSettingsTest<UpscaleConfigTest>(argc, argv);
}

#include "config_test.moc"
