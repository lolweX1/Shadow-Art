"""Procedural 3D mesh builders and Blender asset conversion utilities."""

import os
import subprocess
from panda3d.core import (
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    NodePath,
    Vec3,
)


def make_box_node(name, hx, hy, hz, color=(0.7, 0.7, 0.7, 1.0)):
    """Create a closed, outward-facing 3D box mesh for reliable shadow casting.

    Args:
        name (str): Name assigned to the underlying GeomNode.
        hx (float): Half-extent along the X axis.
        hy (float): Half-extent along the Y axis.
        hz (float): Half-extent along the Z axis.
        color (tuple[float, float, float, float]): RGBA color applied to the node.

    Returns:
        NodePath: A Panda3D NodePath wrapping the generated box geometry.
    """
    vformat = GeomVertexFormat.getV3n3()
    vdata = GeomVertexData(name, vformat, Geom.UHStatic)
    vertex = GeomVertexWriter(vdata, "vertex")
    normal = GeomVertexWriter(vdata, "normal")
    tris = GeomTriangles(Geom.UHStatic)

    faces = [
        ((0, -1, 0), [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)]),
        ((0, 1, 0), [(hx, hy, -hz), (-hx, hy, -hz), (-hx, hy, hz), (hx, hy, hz)]),
        ((1, 0, 0), [(hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz), (hx, -hy, hz)]),
        ((-1, 0, 0), [(-hx, hy, -hz), (-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz)]),
        ((0, 0, 1), [(-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]),
        ((0, 0, -1), [(-hx, hy, -hz), (hx, hy, -hz), (hx, -hy, -hz), (-hx, -hy, -hz)]),
    ]

    idx = 0
    for face_normal, verts in faces:
        for vert in verts:
            vertex.addData3(*vert)
            normal.addData3(*face_normal)
        tris.addVertices(idx, idx + 1, idx + 2)
        tris.addVertices(idx, idx + 2, idx + 3)
        idx += 4

    geom = Geom(vdata)
    geom.addPrimitive(tris)
    node = GeomNode(name)
    node.addGeom(geom)
    np = NodePath(node)
    np.setColor(*color)
    np.setTwoSided(True)
    return np


def make_wedge_node(name, hx, hy, hz, color=(0.65, 0.65, 0.65, 1.0)):
    """Create a closed 3D triangular prism (ramp) sloping upward from -X to +X.

    Args:
        name (str): Name assigned to the underlying GeomNode.
        hx (float): Half-extent along the X axis.
        hy (float): Half-extent along the Y axis.
        hz (float): Half-extent along the Z axis.
        color (tuple[float, float, float, float]): RGBA color applied to the node.

    Returns:
        NodePath: A Panda3D NodePath wrapping the generated wedge geometry.
    """
    vformat = GeomVertexFormat.getV3n3()
    vdata = GeomVertexData(name, vformat, Geom.UHStatic)
    vertex = GeomVertexWriter(vdata, "vertex")
    normal = GeomVertexWriter(vdata, "normal")
    tris = GeomTriangles(Geom.UHStatic)

    blf = (-hx, -hy, -hz)
    brf = (hx, -hy, -hz)
    trf = (hx, -hy, hz)
    blb = (-hx, hy, -hz)
    brb = (hx, hy, -hz)
    trb = (hx, hy, hz)

    idx = 0

    def add_quad(face_normal, v0, v1, v2, v3):
        nonlocal idx
        for vert in (v0, v1, v2, v3):
            vertex.addData3(*vert)
            normal.addData3(*face_normal)
        tris.addVertices(idx, idx + 1, idx + 2)
        tris.addVertices(idx, idx + 2, idx + 3)
        idx += 4

    def add_tri(face_normal, v0, v1, v2):
        nonlocal idx
        for vert in (v0, v1, v2):
            vertex.addData3(*vert)
            normal.addData3(*face_normal)
        tris.addVertices(idx, idx + 1, idx + 2)
        idx += 3

    slope_n = Vec3(-hz, 0, hx)
    slope_n.normalize()
    add_quad((slope_n.x, slope_n.y, slope_n.z), blf, trf, trb, blb)
    add_quad((0, 0, -1), blb, brb, brf, blf)
    add_quad((1, 0, 0), brf, brb, trb, trf)
    add_tri((0, -1, 0), blf, brf, trf)
    add_tri((0, 1, 0), brb, blb, trb)

    geom = Geom(vdata)
    geom.addPrimitive(tris)
    node = GeomNode(name)
    node.addGeom(geom)
    np = NodePath(node)
    np.setColor(*color)
    np.setTwoSided(True)
    return np


def convert_blend_to_glb(blend_path, glb_path):
    """Export a Blender (.blend) file to glTF (.glb) via headless Blender CLI if needed.

    Args:
        blend_path (str): Path to the source .blend file.
        glb_path (str): Destination path for the exported .glb file.

    Returns:
        bool: True if the .glb exists or was exported successfully, False otherwise.
    """
    if os.path.exists(glb_path):
        return True
    if not os.path.exists(blend_path):
        return False

    os.makedirs(os.path.dirname(glb_path), exist_ok=True)
    cmd = [
        "blender",
        "-b",
        blend_path,
        "--python-expr",
        f"import bpy; bpy.ops.export_scene.gltf(filepath='{glb_path}')",
    ]
    try:
        subprocess.run(cmd, check=True)
        return os.path.exists(glb_path)
    except Exception:
        return False