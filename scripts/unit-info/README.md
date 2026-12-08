# Unit Info

Reforged-only JASS/Lua unit information overlay.

Commands:

- `movespeed`: toggle the selected unit's current movement-speed text.
- `attackrange`: toggle the attack-range circle for a selected ranged unit
  or building.
- `unitinfo`: print command help.

Both switches are per player and default to OFF. The module creates one
permanent text tag and one hidden range effect per player during initialization,
then reuses them. A single `0.05` second timer updates only the local player's
selection and never scans the map.

The range circle uses the built-in
`UI\Feedback\SelectionCircle\SelectionCircle.mdx` model. Its measured
horizontal radius is `53.977561948143496`; the effect is scaled to the selected
unit's current weapon range. The HD `SelectionCircleUnit.mdx` path is avoided
because it is a 396-byte header-only model with no renderable geoset.
