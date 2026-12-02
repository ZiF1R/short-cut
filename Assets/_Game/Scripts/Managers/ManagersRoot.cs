using Assets.Game.Scripts.Managers;
using UnityEngine;

[DefaultExecutionOrder(-100)]
public class ManagersRoot : Singleton<ManagersRoot>
{
	[SerializeField] private InputManager _input;
	[SerializeField] private GameManager _game;
	[SerializeField] private AudioManager _audio;

	public InputManager Input => _input;
	public GameManager Game => _game;
	public AudioManager Audio => _audio;
}
