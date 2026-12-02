using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

public class LevelUIController : MonoBehaviour
{
	[Header("Buttons")]
	[SerializeField] private Button _restartButton;
	[SerializeField] private Button _menuButton;

	private Player _player;

	private void Awake()
	{
		string sceneName = SceneManager.GetActiveScene().name;

		if (!sceneName.StartsWith("Level_"))
		{
			gameObject.SetActive(false);
			return;
		}

		if (_restartButton != null) _restartButton.onClick.AddListener(RestartLevel);
		if (_menuButton != null) _menuButton.onClick.AddListener(GoToMenu);
	}

	private void OnEnable()
	{
		if (_player == null)
			_player = FindAnyObjectByType<Player>();
	}

	private void RestartLevel()
	{
		ManagersRoot.Instance?.Audio?.PlaySfx(AudioManager.Sfx.UiClick);
		if (_player != null)
		{
			_player.ResetPosition();
		}
	}

	private void GoToMenu()
	{
		ManagersRoot.Instance?.Audio?.PlaySfx(AudioManager.Sfx.UiClick);
		StartCoroutine(ManagersRoot.Instance.Game.LoadMenuDelayed());
	}
}
