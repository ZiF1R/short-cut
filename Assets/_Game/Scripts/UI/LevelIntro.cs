using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;

[RequireComponent(typeof(ScreenTransition))]
public class LevelIntro : MonoBehaviour
{
	[Header("Поведение")]
	public bool fadeInMenu = true;
	public string fallbackSection = "LEVEL";

	[Header("Подсветка старта")]
	[Tooltip("Пауза после старта интро, чтобы шторка успела уйти")]
	public float spotlightDelayPadding = 0.05f;

	private ScreenTransition _transition;
	private LevelSpotlight _spotlight;

	void Awake()
	{
		_transition = GetComponent<ScreenTransition>();

		_spotlight = GetComponent<LevelSpotlight>();
		if (_spotlight == null) _spotlight = FindAnyObjectByType<LevelSpotlight>();
	}

	IEnumerator Start()
	{
		bool isLevel = GameManager.TryParseLevelScene(
			SceneManager.GetActiveScene().name, out int sectionId, out int levelId);

		if (!isLevel)
		{
			if (fadeInMenu) _transition.PlayIntro();
			yield break;
		}

		Player player = FindAnyObjectByType<Player>();
		FinishTrigger finish = FindAnyObjectByType<FinishTrigger>();

		if (player != null) player.SetFrozen(true);

		if (_spotlight != null && player != null && finish != null)
		{
			StartCoroutine(_spotlight.Play(
				player.transform,
				finish.transform,
				_transition.fadeInDuration + spotlightDelayPadding,
				_transition.font));
		}

		yield return _transition.PlayIntro(BuildTitle(sectionId, levelId));

		// если титр короче пульса (или выключен) — не отпускаем игрока раньше времени
		if (_spotlight != null && player != null)
		{
			float introLength = IntroLength();
			float pulseEnd = _transition.fadeInDuration + spotlightDelayPadding + _spotlight.pulseDuration;

			if (pulseEnd > introLength)
				yield return new WaitForSecondsRealtime(pulseEnd - introLength);
		}

		if (player != null) player.SetFrozen(false);
	}

	float IntroLength()
	{
		float fade = _transition.fadeInDuration;
		if (!_transition.showTitle) return fade;

		float title = _transition.titleDelay
			+ _transition.titleFadeIn
			+ _transition.titleHold
			+ _transition.titleFadeOut;

		return Mathf.Max(fade, title);
	}

	string BuildTitle(int sectionId, int levelId)
	{
		string sectionName = fallbackSection;

		if (ManagersRoot.Instance != null && ManagersRoot.Instance.Game != null)
		{
			LevelsDatabase database = ManagersRoot.Instance.Game.database;

			if (database != null)
			{
				SectionData section = System.Array.Find(database.sections, s => s.id == sectionId);

				if (section != null && !string.IsNullOrEmpty(section.sectionName))
					sectionName = section.sectionName;
			}
		}

		return $"{sectionName} / {levelId:00}";
	}
}
