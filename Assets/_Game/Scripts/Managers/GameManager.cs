using System.Collections;
using System.Linq;
using UnityEngine;
using UnityEngine.SceneManagement;

public class GameManager : MonoBehaviour
{
	[Header("References")]
	public LevelsDatabase database;

	[Header("Переход между уровнями")]
	[Tooltip("Пауза после финиша, чтобы успели проиграться эффекты")]
	public float finishDelay = 0.45f;

	private const int MENU_SCENE_INDEX = 0;

	private bool _transitioning;

	private ScreenTransition _transition;
	private Player _player;
	private Coroutine _introRoutine;

	void Start()
	{
		FinishTrigger.OnFinishReached += HandleLevelComplete;
	}

	private void OnDestroy()
	{
		FinishTrigger.OnFinishReached -= HandleLevelComplete;
	}

	void OnEnable() => SceneManager.sceneLoaded += OnSceneLoaded;
	void OnDisable() => SceneManager.sceneLoaded -= OnSceneLoaded;

	void OnSceneLoaded(Scene scene, LoadSceneMode mode) => _transitioning = false;

	public static bool TryParseLevelScene(string sceneName, out int sectionId, out int levelId)
	{
		sectionId = -1;
		levelId = -1;

		string[] parts = sceneName.Split('_');
		if (parts.Length != 3) return false;

		return int.TryParse(parts[1], out sectionId)
			&& int.TryParse(parts[2], out levelId);
	}

	void HandleLevelComplete()
	{
		var (sectionId, levelId) = GetCurrentLevelData();
		if (sectionId < 0 || levelId < 0) return;

		if (_transitioning) return;
		_transitioning = true;

		ManagersRoot.Instance?.Audio?.PlaySfx(AudioManager.Sfx.Finish);
		PlayerPrefsManager.SetLevelComplete(sectionId, levelId);
		StartCoroutine(LoadNextLevelDelayed(sectionId, levelId));
	}

	public IEnumerator LoadMenuDelayed()
	{
		//if (finishDelay > 0f) yield return new WaitForSeconds(finishDelay);

		ScreenTransition transition = FindAnyObjectByType<ScreenTransition>();
		if (transition != null)
			yield return transition.FadeOut();

		SceneManager.LoadScene(MENU_SCENE_INDEX);
	}

	public IEnumerator LoadNextLevelDelayed(int sectionId, int levelId)
	{
		if (finishDelay > 0f) yield return new WaitForSeconds(finishDelay);

		ScreenTransition transition = FindAnyObjectByType<ScreenTransition>();
		if (transition != null)
			yield return transition.FadeOut();

		LoadNextLevel(sectionId, levelId);
	}

	(int sectionId, int levelId) GetCurrentLevelData()
	{
		string scene = SceneManager.GetActiveScene().name; // Level_0_1
		string[] parts = scene.Split('_');

		if (parts.Length == 3
			&& int.TryParse(parts[1], out int sectionId)
			&& int.TryParse(parts[2], out int levelId))
		{
			return (sectionId, levelId);
		}

		return (-1, -1);
	}

	void LoadNextLevel(int curSection, int curLevel)
	{
		// TODO: show level name at the beginning

		if (database == null)
		{
			Debug.LogError("GameManager: не назначен LevelsDatabase");
			return;
		}

		SectionData currentSection = database.sections.FirstOrDefault((section) => section.id == curSection);

		if (currentSection == null)
		{
			Debug.LogError($"Секция {curSection} не найдена в GameManager.sections");
			SceneManager.LoadScene(MENU_SCENE_INDEX);
			return;
		}

		int sectionLength = currentSection.levels.Length;
		LevelData next = currentSection.levels.FirstOrDefault(l => !PlayerPrefsManager.IsLevelComplete(curSection, l.id));

		if (next != null)
		{
			LoadLevel(curSection, next.id);
			return;
		}

		SectionData nextSection = database.sections.OrderBy(s => s.id).FirstOrDefault(s => s.id > curSection);

		if (nextSection != null)
			LoadLevel(nextSection.id, nextSection.levels[0].id);
		else
			FinishGame();
	}

	void FinishGame()
	{
		Debug.Log("Игра полностью пройдена!");

		ManagersRoot.Instance?.Audio?.PlaySfx(AudioManager.Sfx.Win);

		// после FadeOut экран уже чёрный — показываем финальный оверлей
		GameCompleteScreen.Show(database);
	}

	static public void LoadLevel(int sectionId, int levelId)
	{
		string sceneName = $"Level_{sectionId}_{levelId}";

		if (Application.CanStreamedLevelBeLoaded(sceneName))
		{
			SceneManager.LoadScene(sceneName);
			return;
		}
		else if (SceneManager.GetActiveScene().buildIndex != MENU_SCENE_INDEX)
		{
			SceneManager.LoadScene(MENU_SCENE_INDEX);
		}

		Debug.LogError($"Сцена {sceneName} не найдена! Добавьте её в Build Settings.");
	}

	void RestartScene()
	{
		int currentSceneIndex = SceneManager.GetActiveScene().buildIndex;
		SceneManager.LoadScene(currentSceneIndex);
	}
}
