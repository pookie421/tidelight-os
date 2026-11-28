# Design

Tidelight’s visual language is light, coastal, and Aqua-inspired. It uses an
original wallpaper, a translucent dock, a lightweight window frame, and a
Welcome app. Make those surfaces work together and keep everyday actions
easy to recognize. [Project preview](../../README.md)

## Propose an interface change

1. Name the task and the point where someone gets stuck.
2. Show the current and proposed interface with screenshots, a sketch, or
   a short written description.
3. Include the controls’ text and states for default, focus, hover, pressed,
   disabled, and an error or empty state where applicable.
4. Describe the smallest supported layout you tested and how the interface
   behaves with larger text, a different theme, or reduced motion where
   relevant.
5. Check the interaction with mouse and keyboard, and share the result.

Changes can start with the [GTK theme and window decoration](../../overlay/usr/share/themes/Tidelight),
[Welcome styles](../../overlay/usr/share/tidelight/welcome.css), or
[Xfce panel settings](../../overlay/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml).
Prefer a small patch when an existing control can support the workflow.
[Accessibility review](accessibility.md)

## Contribute artwork

Use original artwork or material with permission for redistribution. Include
the creator, source, license or permission, and editable source if available.
For a wallpaper, check what happens when the desktop crops it to a different
aspect ratio and confirm that the panel and dock remain readable. For icons,
check the size used in the dock or menu and include an accessible name for
icon-only controls.

Share visual ideas in an issue or draft pull request so contributors can review
the assets and test how they fit the desktop.
[Feature proposal](https://github.com/pookie421/tidelight-os/issues/new?template=05-proposal.yml)
