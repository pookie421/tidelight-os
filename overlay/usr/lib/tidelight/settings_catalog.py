"""Page identifiers shared by Settings and application search."""

PAGES = {
    "appearance": ("Appearance", "preferences-desktop-appearance", "light dark theme font icons text size"),
    "desktop": ("Desktop", "user-desktop", "background wallpaper picture icons menus"),
    "glass": ("Prism glass", "preferences-system", "contrast transparency tint motion highlights dock"),
    "displays": ("Displays", "video-display", "resolution rotation scale monitor refresh arrangement"),
    "network": ("Network", "network-wireless", "connections wifi wi-fi wireless ethernet vpn dns ip"),
    "sound": ("Sound", "audio-volume-high", "volume mute speaker output microphone input audio"),
    "notifications": ("Notifications", "preferences-system-notifications", "do not disturb alerts history"),
    "power": ("Power & lock", "battery", "battery sleep suspend screensaver idle lock screen"),
    "keyboard": ("Keyboard", "input-keyboard", "layout language repeat typing numlock"),
    "shortcuts": ("Shortcuts", "preferences-desktop-keyboard-shortcuts", "keyboard commands hotkeys"),
    "mouse": ("Mouse & touchpad", "input-mouse", "pointer cursor scrolling speed double click"),
    "windows": ("Windows", "preferences-system-windows", "window manager focus snapping shadows compositor tweaks"),
    "workspaces": ("Workspaces", "preferences-desktop-multitasking", "virtual desktops margins names"),
    "accessibility": ("Accessibility", "preferences-desktop-accessibility", "sticky slow bounce mouse keys screen reader"),
    "apps": ("Default apps", "applications-other", "browser email terminal folder file types mime"),
    "media": ("Files & media", "drive-removable-media", "file manager thunar automount removable storage hidden"),
    "color": ("Display color", "preferences-color", "colour gamma brightness white balance"),
    "session": ("Session & startup", "system-log-out", "sign in login autostart hub logout"),
    "time": ("Date & time", "preferences-system-time", "clock timezone region ntp"),
    "system": ("System", "computer", "about device name hostname account user updates storage"),
    "advanced": ("Advanced", "preferences-other", "settings editor channels properties xfconf panel"),
}

# Installed legacy menu IDs still have useful translated names and keywords.
# Keep those search terms and open the corresponding native page.
ROUTES = {
    "xfce-backdrop-settings": "desktop", "xfce-ui-settings": "appearance",
    "xfce-display-settings": "displays", "xfce-keyboard-settings": "keyboard",
    "xfce-mouse-settings": "mouse", "xfce-session-settings": "session",
    "xfce-settings-manager": "appearance", "xfce-wm-settings": "windows",
    "xfce-wmtweaks-settings": "windows", "xfce-workspaces-settings": "workspaces",
    "xfce4-accessibility-settings": "accessibility", "xfce4-mime-settings": "apps",
    "xfce4-notifyd-config": "notifications", "xfce4-power-manager-settings": "power",
    "xfce4-screensaver-preferences": "power", "xfce4-settings-editor": "advanced",
    "thunar-settings": "media", "thunar-volman-settings": "media",
    "xfce4-color-settings": "color", "panel-preferences": "glass",
    "xfce4-about": "system", "nm-connection-editor": "network",
    "org.pulseaudio.pavucontrol": "sound",
}
