using UnityEngine;
using UnityEngine.InputSystem;

/// <summary>
/// Полноэкранный режим в WebGL-билде: клавиша F переключает fullscreen браузера.
/// Должен висеть на объекте камеры (есть во всех сценах).
/// </summary>
public class FullscreenToggle : MonoBehaviour
{
	void Update()
	{
		Keyboard keyboard = Keyboard.current;
		if (keyboard == null) return;

		if (keyboard.fKey.wasPressedThisFrame)
			Screen.fullScreen = !Screen.fullScreen;
	}
}
