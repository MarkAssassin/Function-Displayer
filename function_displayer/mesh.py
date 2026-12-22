"""Build the surface once, then project and sort its faces as NumPy arrays."""
import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.colors import Normalize
from matplotlib.path import Path


def boundary_points(fn, inside, outside):
    """Approach each boundary from the finite side, keeping shared edges watertight."""
    a = inside[:, :2].copy()
    b = outside[:, :2].copy()
    for _ in range(44):
        mid = (a+b)*.5
        finite = np.isfinite(fn(*mid.T))
        a[finite] = mid[finite]
        b[~finite] = mid[~finite]
    return np.column_stack((a, fn(*a.T)))


def disk_surface(fn, bounds, n):
    """Use concentric rings when a disk or ellipse fills the sampling box.

    Verify both sides of the perimeter and evaluate the original function
    throughout. A domain with holes falls back to rectangular clipping.
    """
    l, r, b, t = bounds
    center = np.array([(l+r)/2, (b+t)/2])
    angles = np.linspace(0, 2*np.pi, 96, endpoint=False)
    rays = np.column_stack((np.cos(angles)*(r-l)/2, np.sin(angles)*(t-b)/2))
    outside = center + rays*(1+1e-8)
    if np.isfinite(fn(*outside.T)).any():
        return None
    # Equal angular increments on a hemisphere put more rings near its
    # vertical tangent. Stay just inside the rim to avoid roundoff in sqrt.
    radii = np.sin(np.linspace(0, np.pi/2, n//2+1))[1:]
    radii[-1] = 1 - 8*np.finfo(float).eps
    # Fewer longitudes at the pole avoid a dark knot of near-coincident
    # edges. At each doubling, two outer edges meet one inner edge.
    rings = [center[None, :]]
    inner = np.array([0])
    next_id = 1
    bands = []
    for radius in radii:
        stride = 8 if radius < .12 else 4 if radius < .25 else 2 if radius < .5 else 1
        ring = center + radius*rays[::stride]
        outer = np.arange(next_id, next_id+len(ring))
        ids = np.repeat(inner, len(outer)//len(inner))
        bands.append(np.column_stack((ids, outer, np.roll(outer, -1), np.roll(ids, -1))))
        rings.append(ring)
        next_id += len(ring)
        inner = outer
    xy = np.vstack(rings)
    z = fn(*xy.T)
    if not (np.abs(z) < 1e100).all():
        return None
    return np.column_stack((xy, z)), np.vstack(bands)


def sample_surface(fn, bounds, n=57):
    left, right, bottom, top = bounds
    x, y = np.meshgrid(np.linspace(left, right, n), np.linspace(bottom, top, n))
    points = np.column_stack((x.ravel(), y.ravel(), fn(x, y).ravel()))
    z = points[:, 2]
    finite = np.abs(z) < 1e100
    if not finite.all() and finite.any():
        axis2 = np.linspace(-1, 1, n)**2
        radius2 = (axis2[:, None]+axis2).ravel()
        if (finite[radius2 < 1-1e-10].all() and not finite[radius2 > 1+1e-10].any()):
            disk = disk_surface(fn, bounds, n)
            if disk is not None:
                return disk
    i = np.arange(n*n).reshape(n, n)[:-1, :-1].ravel()
    cells = np.column_stack((i, i+1, i+n+1, i+n))
    counts = finite[cells].sum(axis=1)
    quads = cells[counts == 4]
    partial = cells[(counts > 0) & (counts < 4)]
    if not len(partial):
        return points, quads

    # Each crossing is identified by its inside and outside vertex numbers.
    # Adjacent polygons therefore share exactly the same boundary vertex.
    first, second = partial.ravel(), np.roll(partial, -1, axis=1).ravel()
    crossed = finite[first] != finite[second]
    a, b = first[crossed], second[crossed]
    edges = np.unique(np.column_stack((np.where(finite[a], a, b),
                                       np.where(finite[a], b, a))), axis=0)
    rim = boundary_points(fn, points[edges[:, 0]], points[edges[:, 1]])
    # Do not extend a pole towards infinity and ruin the z scale.
    low, high = z[finite].min(), z[finite].max()
    margin = max(high-low, .01)
    usable = (rim[:, 2] >= low-margin) & (rim[:, 2] <= high+margin)
    lookup = {tuple(edge): len(points)+k for k, edge in enumerate(edges) if usable[k]}
    clipped = []
    for cell in partial:
        polygon = []
        for k, current in enumerate(cell):
            previous = cell[k-1]
            if finite[current] != finite[previous]:
                edge = (current, previous) if finite[current] else (previous, current)
                if edge not in lookup:
                    break
                polygon.append(lookup[edge])
            if finite[current]:
                polygon.append(current)
        else:
            if len(polygon) == 6:
                # Opposite corners in the domain form two disjoint triangles.
                for k, v in enumerate(polygon):
                    if v < len(points):
                        clipped.append([polygon[k-1], v, polygon[(k+1) % 6]])
            else:
                clipped.append(polygon)
    if not clipped:
        return points, quads
    # A clipped quad has 3–5 corners. Repeat the last one as padding.
    faces = np.full((len(quads)+len(clipped), 5), -1, dtype=int)
    faces[:len(quads), :4] = quads
    faces[:len(quads), 4] = quads[:, -1]
    for k, polygon in enumerate(clipped, len(quads)):
        faces[k, :len(polygon)] = polygon
        faces[k, len(polygon):] = polygon[-1]
    return np.vstack((points, rim)), faces


class SurfaceMesh(PathCollection):
    """One fixed mesh for rotation, zoom, the resting view and PNG export."""
    def __init__(self, vertices, faces, cmap):
        # Remove undefined and unused samples before projection.
        used, remap = np.unique(faces, return_inverse=True)
        self.vertices = vertices[used]
        self.faces = remap.reshape(faces.shape)
        self.xyz1 = np.column_stack((self.vertices, np.ones(len(used))))
        heights = self.vertices[:, 2]
        colors = Normalize(heights.min(), heights.max())(heights)
        self.colors = cmap(colors[self.faces].mean(axis=1))
        # Each Path shares a row of this contiguous projection buffer. No
        # Python loop constructing thousands of new paths on mouse motion.
        self.xy = np.zeros((len(faces), faces.shape[1]+1, 2))
        paths = [Path(row, closed=True) for row in self.xy]
        super().__init__(paths, linewidths=.24, edgecolors=(.08, .19, .42, .24),
                         facecolors=self.colors, antialiaseds=True)

    def do_3d_projection(self):
        projected = self.xyz1 @ self.axes.get_proj().T
        projected[:, :3] /= projected[:, 3:]
        depth = projected[self.faces, 2].mean(axis=1)
        order = np.argsort(depth)[::-1]
        self.xy[:, :-1] = projected[self.faces[order], :2]
        self.xy[:, -1] = self.xy[:, 0]
        self.set_facecolors(self.colors[order])
        return depth.min()
