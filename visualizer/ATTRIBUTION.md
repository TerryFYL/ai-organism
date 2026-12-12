# Anatomy credit

The supplied anatomical asset in `human_mesh_data.js` uses the
[MakeHuman](https://www.makehumancommunity.org/) base mesh, dedicated to the
public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
The 13,524 vertices include the body and eyes. The supplied joint blends,
smoothing, normals and contour lines are retained. The decoder is loaded as a
classic script so local files work without a module server.

The optional online renderer loads Three.js r170 (MIT, Three.js authors)
from jsDelivr. The offline renderer uses the same mesh in Canvas 2D.
