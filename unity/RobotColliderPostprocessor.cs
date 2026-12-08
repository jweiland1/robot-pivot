// Put this file in any Editor folder of a Unity project (e.g. Assets/Editor/).
// When a model (.fbx) is imported, every child named UCX_* becomes a convex MeshCollider
// with its renderer removed, so the colliders made by colliders.py work with no manual setup.
using UnityEditor;
using UnityEngine;

public class RobotColliderPostprocessor : AssetPostprocessor
{
    void OnPostprocessModel(GameObject root)
    {
        foreach (var t in root.GetComponentsInChildren<Transform>(true))
        {
            if (!t.name.StartsWith("UCX_")) continue;
            var filter = t.GetComponent<MeshFilter>();
            if (filter == null || filter.sharedMesh == null) continue;
            var col = t.gameObject.AddComponent<MeshCollider>();
            col.sharedMesh = filter.sharedMesh;
            col.convex = true;
            var r = t.GetComponent<MeshRenderer>();
            if (r != null) Object.DestroyImmediate(r);
            Object.DestroyImmediate(filter);
        }
    }
}
