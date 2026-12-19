using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Editor.Tools {
    [InitializeOnLoad]
    internal static class MissingBehaviourDiagnostics {
        private static bool _pending;

        static MissingBehaviourDiagnostics() {
            Application.logMessageReceived += OnMessage;
            SceneManager.sceneLoaded += OnSceneLoaded;
            // Also inspect the current session if the Editor recompiled during play.
            if(EditorApplication.isPlaying) EditorApplication.delayCall += Scan;
        }

        private static void OnMessage(string message, string stack, LogType type) {
            if(type != LogType.Warning || !message.Contains("on this Behaviour is missing")) return;
            if(_pending) return;
            _pending = true;
            EditorApplication.delayCall += ScanWhenReady;
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode) {
            // Native deserialization warnings can bypass the managed log callback.
            if(scene.path == "Assets/Scenes/MainMenu.unity") _pending = true;
            if(!_pending) return;
            EditorApplication.delayCall -= ScanWhenReady;
            EditorApplication.delayCall += ScanWhenReady;
        }

        private static void ScanWhenReady() {
            if(!_pending) return;
            // Scene objects can still be unavailable during asynchronous deserialization.
            for(var i = 0; i < SceneManager.sceneCount; i++) {
                if(!SceneManager.GetSceneAt(i).isLoaded) return;
            }
            Scan();
        }

        [MenuItem("Tools/HOP/Find Missing Behaviours in Loaded Objects")]
        private static void Scan() {
            _pending = false;
            var count = 0;
            var driverFound = false;
            // Includes inactive objects, DontDestroyOnLoad and already loaded prefab assets.
            foreach(var go in Resources.FindObjectsOfTypeAll<GameObject>()) {
                if(go == null) continue;
                if(go.name == "EventBusFailureDiagnosticsDriver")
                    driverFound = go.GetComponent("EventBusFailureDiagnosticsDriver") != null;
                if(GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(go) == 0) continue;
                var path = go.name;
                for(var parent = go.transform.parent; parent != null; parent = parent.parent)
                    path = parent.name + "/" + path;

                var source = EditorUtility.IsPersistent(go)
                    ? AssetDatabase.GetAssetPath(go)
                    : PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(go);
                var components = go.GetComponents<Component>();
                for(var i = 0; i < components.Length; i++) {
                    if(components[i] != null) continue;
                    count++;
                    Debug.Log($"[HOP Missing] Scene '{go.scene.name}' object '{path}' component index {i} " +
                              $"asset '{source}'", go);
                }
            }
            Debug.Log($"[HOP Missing] Found {count} missing component slots across loaded scenes and assets. Driver resolved: {driverFound}.");
        }
    }
}
