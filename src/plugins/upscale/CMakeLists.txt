#######################################
# Effect

set(upscale_SOURCES
    application.cpp
    autorequest.cpp
    display.cpp
    diagnostics.cpp
    eligibility.cpp
    eligibility_over.cpp
    refusaltext.cpp
    framestatistics.cpp
    gamerecognition.cpp
    main.cpp
    matching.cpp
    logicalsize.cpp
    modeoverride.cpp
    legacysettings.cpp
    pattern.cpp
    settings.cpp
    waylandscale.cpp
    waylandresize.cpp
    waylandinitial.cpp
    observation.cpp
    overlay.cpp
    placement.cpp
    scaler.cpp
    scalerfilters.cpp
    snapshot.cpp
    snapshot_headsup.cpp
    snapshot_metrics.cpp
    upscale.cpp
    upscale_failure.cpp
    upscale_over.cpp
    upscale_display.cpp
    windowidentity.cpp
    x11proxypolicy.cpp
    x11geometry.cpp
    x11modes.cpp
    pictureinput.cpp
    tabletinput.cpp
    touchinput.cpp
    x11input.cpp
    x11resolution.cpp
    x11resolution_events.cpp
    x11resolution_startup.cpp
    x11resolution_present.cpp
    x11resolution_validate.cpp
    upscale.qrc
)

kconfig_add_kcfg_files(upscale_SOURCES upscaleconfig.kcfgc)

# The effect's own application defaults, beside the session's other
# configuration defaults. A user's changes go to their own file of the same
# name, which KConfig layers over this one.
install(FILES kwinupscalerc DESTINATION ${KDE_INSTALL_CONFDIR})

kwin_add_builtin_effect(upscale ${upscale_SOURCES})
target_link_libraries(upscale PRIVATE
    kwin

    Qt::DBus
    KF6::ConfigGui
    KF6::I18n
    Libdrm::Libdrm
    XCB::XCB
    XCB::RANDR
    XCB::RES
)

#######################################
# Config

if (KWIN_BUILD_KCMS)
    set(kwin_upscale_config_SRCS
        upscale_config.cpp
        proxycontrols.cpp
        displaycontrols.cpp
        applicationcontrols.cpp
        submission.cpp
        resolutionchoice.cpp
        resolutionpreview.cpp
        sliderfield.cpp
        application.cpp
        identitycontrols.cpp
        legacysettings.cpp
        matching.cpp
        pattern.cpp
        settings.cpp
        settingcontrols.cpp
        settingtext.cpp
        inheritedmark.cpp
        methodcontrols.cpp
        applicationeditor.cpp
        applicationeditor_details.cpp
        applicationeditor_window.cpp
        placement.cpp
    )
    kconfig_add_kcfg_files(kwin_upscale_config_SRCS upscaleconfig.kcfgc)
    kwin_add_effect_config(kwin_upscale_config ${kwin_upscale_config_SRCS})
    target_link_libraries(kwin_upscale_config
        KF6::KCMUtils
        KF6::CoreAddons
        KF6::ConfigGui
        KF6::I18n
        Qt::DBus
        Qt::Widgets
    )
endif()
