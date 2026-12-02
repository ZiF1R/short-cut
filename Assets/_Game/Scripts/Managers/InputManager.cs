using UnityEngine;

namespace Assets.Game.Scripts.Managers
{
	public class InputManager : MonoBehaviour
	{
		private GameControls _controls;

		public Vector2 Movement => _controls.Player.Move.ReadValue<Vector2>();

		void Awake() => _controls = new GameControls();
		void OnEnable() => _controls.Player.Enable();
		void OnDisable() => _controls.Player.Disable();
		void OnDestroy() => _controls.Dispose();
	}
}
