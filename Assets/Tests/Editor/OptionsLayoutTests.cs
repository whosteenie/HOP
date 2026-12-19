using System.Collections;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.TestTools;
using UnityEngine.UIElements;

namespace Tests.Editor {
    public class OptionsLayoutTests {
        private sealed class LayoutWindow : EditorWindow { }

        [UnityTest]
        public IEnumerator LongDescriptionsWrapWithoutMovingTheDivider() {
            if(SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null)
                Assert.Ignore("Layout measurement needs an editor graphics device.");
            var window = ScriptableObject.CreateInstance<LayoutWindow>();
            try {
                window.ShowUtility();
                var root = window.rootVisualElement;
                root.style.width = 1280;
                root.style.height = 720;
                root.styleSheets.Add(AssetDatabase.LoadAssetAtPath<StyleSheet>(
                    "Assets/UI Toolkit/Styles/Screens/Shared/options/options-panel.uss"));
                AssetDatabase.LoadAssetAtPath<VisualTreeAsset>(
                    "Assets/UI Toolkit/Components/OptionsPanel.uxml").CloneTree(root);
                var panel = root.Q("options-panel");
                panel.style.height = Length.Percent(100);
                panel.style.display = DisplayStyle.Flex;
                var details = panel.Q("options-description-panel");
                var body = panel.Q<Label>("options-description-body");
                var title = panel.Q<Label>("options-description-title");
                body.text = "Short";
                yield return null;
                yield return null;
                var divider = details.layout.x;
                var height = body.layout.height;
                Assert.That(divider, Is.GreaterThan(760));
                Assert.That(height, Is.GreaterThan(0));
                body.text = "A longer explanation needs multiple lines of text so it can explain what this setting does " +
                            "without pushing the controls or their separating line to the left.";
                title.text = "A lengthy section title that also needs to wrap";
                yield return null;
                yield return null;
                Assert.That(details.layout.x, Is.EqualTo(divider).Within(0.5f));
                Assert.That(body.layout.height, Is.GreaterThan(height));
                Assert.That(body.layout.width, Is.LessThanOrEqualTo(details.contentRect.width + 1));
            } finally {
                window.Close();
            }
        }
    }
}
