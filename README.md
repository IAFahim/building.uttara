# One Dhaka Walk-up

A documented, editable reconstruction study of one ordinary Uttara walk-up, not a generic Dhaka kit. This models a historical condition, not a survey of the building today. The [rotatable viewer](https://iafahim.github.io/building.uttara/) works once Pages is enabled; its [source](./index.html) is here. Edit [the original Blender file](model/uttara-walkup.blend). The GLB is portable.

## Ground-floor evidence

| Element | What the evidence supports | What is still unverified |
|---|---|---|
| Street frontage | The built frontage photograph shows a pale horizontal metal gate with two low gridded inserts on the right and a brick return. | Exact widths, gauge, hinge direction, and which leaf is used by pedestrians. |
| Vehicle access | The ground plan depicts a parking zone in the street-facing half, with four car silhouettes. The text describes roughly half the ground floor as garage space. | As-built stall striping, clearances, ramp slope, gate movement, and present-day condition. |
| Pedestrian entrance | The plan shows a stair/core next to the parking zone. | The exact street-to-stair route, threshold levels, and door geometry. The model does not assert a separate pedestrian gate. |
| Barandas and envelope | The built photo shows the narrow recessed stack, pale painted surfaces, warmer masonry fin, and faded blue bands. | Full side and rear elevations, metric heights, and concealed structure. |

Primary source: Mamun Rashid (BUET), [*Housing at Uttara Model Town in Dhaka City*](https://www.lth.se/fileadmin/hdm/alumni/papers/hd2002/hd2002-01.pdf#page=10), pp. 1-10–1-11, figures 6–9. Historical PDF SHA-256: `6ec913eeeecb0c779f8f7a6a12d2dfac7df0ed8528bef5a789171e8d49c2c006`. Figure 6 is a design elevation; it depicts different ground-level frontage than the built photograph. This study follows the photograph for the exterior and the plan for the approximate spatial arrangement. Raw third-party photographs and drawings are not redistributed.

One Blender unit is one modeled metre; absolute widths, floor heights, and support dimensions are working estimates, not measured dimensions. The rear, side openings, stairs, and parking supports are diagrammatic. Three authored surface families are used: painted plaster/concrete, warm masonry, and metal/glazing. Figures are references, not image textures.

## Rebuild

```sh
blender -b -t 7 --python model/build.py -- "$PWD" render
python model/verify.py
```

The second frontage pass aligned the broad gate panels and grilles with the photograph, and joined the visible rails, mullions, and balcony parapets rather than leaving them floating. The garage and the pedestrian route remain schematic.

The model checks verify geometry and sightlines in this reconstruction. They do not establish accuracy against missing survey data.
