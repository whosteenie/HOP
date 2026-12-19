using UnityEngine;

namespace Events {
    internal sealed class EventBusFailureDiagnosticsDriver : MonoBehaviour {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void CreateInstance() {
            // Avoid creating duplicates if something else already added one.
            if(FindAnyObjectByType<EventBusFailureDiagnosticsDriver>() != null) return;

            var go = new GameObject("EventBusFailureDiagnosticsDriver") {
                hideFlags = HideFlags.HideAndDontSave
            };
            DontDestroyOnLoad(go);
            go.AddComponent<EventBusFailureDiagnosticsDriver>();
        }

        private void Update() {
            EventBusFailureDiagnostics.Tick();
        }

        private void OnApplicationQuit() {
            EventBusFailureDiagnostics.Shutdown();
        }

        private void OnDestroy() {
            EventBusFailureDiagnostics.Shutdown();
        }
    }
}
