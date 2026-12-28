# Design

Use the [Prism UI/UX master specification and component library](../design/README.md)
for screen layouts, interaction states, design values and review criteria.

Prism uses one glass layer for the top bar and Dock. The title bar
holds a pinned navigation control above solid content. Keep labels and
icons crisp. Use blue for primary actions, a solid selected state for
navigation and a visible keyboard focus ring. Native scroll areas end
below the header, so there is no scrolling under a floating bar.

Use simple silhouettes and a strong color for each app. Keep the small
status icons monochrome. The taskbar has a faint highlight at its top
edge. The Dock catches more light. Both lenses bend content near the rim.
Check them against dark wallpaper, pale windows and fine text.

The shell caches cropped wallpaper tiles and composites intersecting
X11 windows into them in stacking order. XDamage events refresh the affected
glass. GTK keeps the labels and controls sharp above it. Test both solid
and transparent modes, including the high contrast outline.

Design references include Apple’s [Materials guidance](https://developer.apple.com/design/human-interface-guidelines/materials),
[Meet Liquid Glass](https://developer.apple.com/videos/play/wwdc2025/219/),
[Get to know the new design system](https://developer.apple.com/videos/play/wwdc2025/356/)
and [WWDC26 refinements](https://developer.apple.com/videos/play/wwdc2026/102/).

Keep app actions recognizable across the
launcher, taskbar, Hub, and Software. [Current release](../releases/2.6-beta3.md)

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
[app styles](../../overlay/usr/share/tidelight/), or
[Tidelight desktop settings](../../overlay/etc/xdg/xdg-tidelight/).
Prefer a small patch when an existing control can support the workflow.
[Accessibility review](accessibility.md)

## Contribute artwork

Use original artwork or material with permission for redistribution. Include
the creator, source, license or permission, and editable source if available.
For a wallpaper, check what happens when the desktop crops it to a different
aspect ratio and confirm that the taskbar remains readable. For icons,
check the size used in the taskbar or launcher and include an accessible name for
icon-only controls.

Share visual ideas in an issue or draft pull request so contributors can review
the assets and test how they fit the desktop.
[Feature proposal](https://github.com/pookie421/tidelight-os/issues/new?template=05-proposal.yml)
