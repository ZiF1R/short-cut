using System.Collections;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

/// <summary>
/// Финальный экран после прохождения всех уровней.
/// Строится целиком в рантайме, чтобы не менять сцены и префабы.
/// </summary>
public class GameCompleteScreen : MonoBehaviour
{
	public const int SORTING_ORDER = 300;

	private static readonly Color BackgroundColor = new Color(0.024f, 0.040f, 0.034f, 1f);
	private static readonly Color PanelColor = new Color(0.043f, 0.071f, 0.061f, 0.98f);
	private static readonly Color FrameColor = new Color(0.2745f, 1f, 0.6118f, 1f);
	private static readonly Color TextColor = new Color(0.85f, 1f, 0.91f, 1f);
	private static readonly Color DimColor = new Color(0.38f, 0.60f, 0.48f, 1f);
	private static readonly Color ButtonNormalColor = new Color(0.10f, 0.19f, 0.15f, 1f);
	private static readonly Color ButtonHighlightColor = new Color(0.16f, 0.31f, 0.24f, 1f);
	private static readonly Color ButtonPressedColor = new Color(0.06f, 0.12f, 0.095f, 1f);

	private static readonly Vector2 ReferenceResolution = new Vector2(320f, 200f);
	private static readonly Vector2 PanelSize = new Vector2(248f, 150f);

	private static GameCompleteScreen _instance;

	private CanvasGroup _group;
	private RectTransform _panel;
	private Button _menuButton;
	private TMP_Text _hint;

	private bool _leaving;

	/// <summary>
	/// Показать финальный экран. Повторный вызов игнорируется.
	/// </summary>
	public static void Show(LevelsDatabase database)
	{
		if (_instance != null) return;

		var go = new GameObject("GameCompleteScreen");
		_instance = go.AddComponent<GameCompleteScreen>();
		_instance.Build(database);
	}

	private void OnDestroy()
	{
		if (_instance == this) _instance = null;
	}

	private void Update()
	{
		if (_hint == null || _leaving) return;

		// мягкое мигание подсказки
		float wave = 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 3f);
		_hint.color = WithAlpha(DimColor, Mathf.Lerp(0.35f, 0.9f, wave));
	}

	private void Build(LevelsDatabase database)
	{
		var canvas = gameObject.AddComponent<Canvas>();
		canvas.renderMode = RenderMode.ScreenSpaceOverlay;
		canvas.sortingOrder = SORTING_ORDER;

		var scaler = gameObject.AddComponent<CanvasScaler>();
		scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
		scaler.referenceResolution = ReferenceResolution;
		scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
		scaler.matchWidthOrHeight = 0.5f;

		gameObject.AddComponent<GraphicRaycaster>();

		_group = gameObject.AddComponent<CanvasGroup>();
		_group.alpha = 0f;
		_group.interactable = false;
		_group.blocksRaycasts = true;

		var root = (RectTransform)transform;

		// фон: перекрывает игру и заодно ловит клики по кнопкам уровня под оверлеем
		var background = CreateImage("Background", root, BackgroundColor);
		Stretch(background.rectTransform);
		background.raycastTarget = true;

		var panelImage = CreateImage("Panel", root, PanelColor);
		_panel = panelImage.rectTransform;
		SetRect(_panel, PanelSize, Vector2.zero);
		panelImage.raycastTarget = true;

		AddFrame(_panel, 0f, 1f, WithAlpha(FrameColor, 0.9f));
		AddFrame(_panel, 3f, 1f, WithAlpha(FrameColor, 0.25f));

		TMP_FontAsset font = ResolveFont();

		// заголовок
		var title = CreateText(_panel, "Title", "YOU ESCAPED", 15f, FrameColor, font);
		SetRect(title.rectTransform, new Vector2(220f, 22f), new Vector2(0f, 47f));
		title.alignment = TextAlignmentOptions.Center;
		title.characterSpacing = 2f;

		// подзаголовок
		var subtitle = CreateText(_panel, "Subtitle", "ALL LEVELS CLEARED", 6f, DimColor, font);
		SetRect(subtitle.rectTransform, new Vector2(220f, 12f), new Vector2(0f, 27f));
		subtitle.alignment = TextAlignmentOptions.Center;
		subtitle.characterSpacing = 1.5f;

		// разделитель
		var divider = CreateImage("Divider", _panel, WithAlpha(FrameColor, 0.35f));
		SetRect(divider.rectTransform, new Vector2(150f, 1f), new Vector2(0f, 16f));

		// статистика
		var (completedLevels, totalLevels, completedSections, totalSections) = CollectStats(database);

		AddStatRow(_panel, font, "LEVELS", $"{completedLevels} / {totalLevels}", 3f);
		AddStatRow(_panel, font, "SECTIONS", $"{completedSections} / {totalSections}", -9f);

		// кнопка MENU
		var buttonImage = CreateImage("MenuButton", _panel, Color.white);
		SetRect(buttonImage.rectTransform, new Vector2(136f, 26f), new Vector2(0f, -42f));
		buttonImage.raycastTarget = true;

		_menuButton = buttonImage.gameObject.AddComponent<Button>();
		_menuButton.targetGraphic = buttonImage;

		var colors = _menuButton.colors;
		colors.normalColor = ButtonNormalColor;
		colors.highlightedColor = ButtonHighlightColor;
		colors.selectedColor = ButtonHighlightColor;
		colors.pressedColor = ButtonPressedColor;
		colors.disabledColor = ButtonPressedColor;
		colors.colorMultiplier = 1f;
		colors.fadeDuration = 0.08f;
		_menuButton.colors = colors;

		AddFrame(buttonImage.rectTransform, 0f, 1f, WithAlpha(FrameColor, 0.85f));

		var buttonLabel = CreateText(buttonImage.transform, "Label", "MENU", 9f, FrameColor, font);
		Stretch(buttonLabel.rectTransform);
		buttonLabel.alignment = TextAlignmentOptions.Center;
		buttonLabel.characterSpacing = 2f;

		_menuButton.onClick.AddListener(OnMenuClicked);
		_menuButton.navigation = new Navigation { mode = Navigation.Mode.None };

		// подсказка
		_hint = CreateText(_panel, "Hint", "PRESS ENTER", 5f, DimColor, font);
		SetRect(_hint.rectTransform, new Vector2(220f, 10f), new Vector2(0f, -65f));
		_hint.alignment = TextAlignmentOptions.Center;
		_hint.characterSpacing = 1.5f;

		// снимаем выбор с кнопок уровня, чтобы Enter не нажал Restart под оверлеем
		if (EventSystem.current != null)
			EventSystem.current.SetSelectedGameObject(null);

		StartCoroutine(RevealRoutine());
	}

	private IEnumerator RevealRoutine()
	{
		// короткая пауза, чтобы шторка перехода успела стать полностью чёрной
		yield return new WaitForSecondsRealtime(0.15f);

		const float duration = 0.55f;
		float t = 0f;

		while (t < duration)
		{
			t += Time.unscaledDeltaTime;
			float k = Mathf.Clamp01(t / duration);
			float eased = 1f - Mathf.Pow(1f - k, 3f);

			_group.alpha = eased;
			float scale = Mathf.Lerp(0.96f, 1f, eased);
			_panel.localScale = new Vector3(scale, scale, 1f);

			yield return null;
		}

		_group.alpha = 1f;
		_panel.localScale = Vector3.one;
		_group.interactable = true;

		// Enter / Submit сразу работают на кнопке
		if (EventSystem.current != null)
			EventSystem.current.SetSelectedGameObject(_menuButton.gameObject);
	}

	private void OnMenuClicked()
	{
		if (_leaving) return;
		_leaving = true;

		AudioManager audio = FindAnyObjectByType<AudioManager>();
		if (audio != null) audio.PlaySfx(AudioManager.Sfx.UiClick);

		_menuButton.interactable = false;

		if (EventSystem.current != null)
			EventSystem.current.SetSelectedGameObject(null);

		StartCoroutine(ExitRoutine());
	}

	private IEnumerator ExitRoutine()
	{
		// шторка под оверлеем уже чёрная, фиксируем это на случай другого потока
		ScreenTransition transition = FindAnyObjectByType<ScreenTransition>();
		if (transition != null) transition.SetBlack(true);

		const float duration = 0.22f;
		float t = 0f;

		while (t < duration)
		{
			t += Time.unscaledDeltaTime;
			_group.alpha = 1f - Mathf.Clamp01(t / duration);
			yield return null;
		}

		_group.alpha = 0f;
		SceneManager.LoadScene(0); // MainMenu
	}

	private static (int completedLevels, int totalLevels, int completedSections, int totalSections) CollectStats(
		LevelsDatabase database)
	{
		int completedLevels = 0;
		int totalLevels = 0;
		int completedSections = 0;
		int totalSections = 0;

		if (database == null || database.sections == null)
			return (0, 0, 0, 0);

		foreach (SectionData section in database.sections)
		{
			if (section == null || section.levels == null) continue;

			totalSections++;
			int sectionLevels = 0;
			int sectionCompleted = 0;

			foreach (LevelData level in section.levels)
			{
				if (level == null) continue;

				sectionLevels++;
				if (PlayerPrefsManager.IsLevelComplete(section.id, level.id))
					sectionCompleted++;
			}

			totalLevels += sectionLevels;
			completedLevels += sectionCompleted;

			if (sectionLevels > 0 && sectionCompleted == sectionLevels)
				completedSections++;
		}

		return (completedLevels, totalLevels, completedSections, totalSections);
	}

	private static void AddStatRow(Transform parent, TMP_FontAsset font, string label, string value, float y)
	{
		var caption = CreateText(parent, label, label, 7f, DimColor, font);
		SetRect(caption.rectTransform, new Vector2(120f, 11f), new Vector2(-50f, y));
		caption.alignment = TextAlignmentOptions.Left;

		var amount = CreateText(parent, value, value, 7f, TextColor, font);
		SetRect(amount.rectTransform, new Vector2(56f, 11f), new Vector2(82f, y));
		amount.alignment = TextAlignmentOptions.Right;
	}

	private static TMP_FontAsset ResolveFont()
	{
		ScreenTransition transition = FindAnyObjectByType<ScreenTransition>();
		if (transition != null && transition.font != null)
			return transition.font;

		return TMP_Settings.defaultFontAsset;
	}

	private static Image CreateImage(string name, Transform parent, Color color)
	{
		var go = new GameObject(name, typeof(RectTransform));
		go.transform.SetParent(parent, false);

		var image = go.AddComponent<Image>();
		image.color = color;
		image.raycastTarget = false;

		return image;
	}

	private static TextMeshProUGUI CreateText(
		Transform parent, string name, string text, float size, Color color, TMP_FontAsset font)
	{
		var go = new GameObject(name, typeof(RectTransform));
		go.transform.SetParent(parent, false);

		var label = go.AddComponent<TextMeshProUGUI>();
		if (font != null) label.font = font;

		label.text = text;
		label.fontSize = size;
		label.color = color;
		label.raycastTarget = false;
		label.textWrappingMode = TextWrappingModes.NoWrap;
		label.overflowMode = TextOverflowModes.Overflow;
		label.enableAutoSizing = false;

		return label;
	}

	/// <summary>
	/// Прямоугольная рамка по краям родителя. inset — отступ внутрь, thickness — толщина линии.
	/// </summary>
	private static void AddFrame(RectTransform parent, float inset, float thickness, Color color)
	{
		CreateEdge(parent, "FrameTop", color,
			new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0.5f, 1f),
			new Vector2(-inset * 2f, thickness), new Vector2(0f, -inset));

		CreateEdge(parent, "FrameBottom", color,
			new Vector2(0f, 0f), new Vector2(1f, 0f), new Vector2(0.5f, 0f),
			new Vector2(-inset * 2f, thickness), new Vector2(0f, inset));

		CreateEdge(parent, "FrameLeft", color,
			new Vector2(0f, 0f), new Vector2(0f, 1f), new Vector2(0f, 0f),
			new Vector2(thickness, -inset * 2f), new Vector2(inset, inset));

		CreateEdge(parent, "FrameRight", color,
			new Vector2(1f, 0f), new Vector2(1f, 1f), new Vector2(1f, 0f),
			new Vector2(thickness, -inset * 2f), new Vector2(-inset, inset));
	}

	private static void CreateEdge(
		RectTransform parent, string name, Color color,
		Vector2 anchorMin, Vector2 anchorMax, Vector2 pivot,
		Vector2 sizeDelta, Vector2 anchoredPosition)
	{
		Image edge = CreateImage(name, parent, color);
		RectTransform rect = edge.rectTransform;

		rect.anchorMin = anchorMin;
		rect.anchorMax = anchorMax;
		rect.pivot = pivot;
		rect.sizeDelta = sizeDelta;
		rect.anchoredPosition = anchoredPosition;
	}

	private static void SetRect(RectTransform rect, Vector2 size, Vector2 position)
	{
		rect.anchorMin = new Vector2(0.5f, 0.5f);
		rect.anchorMax = new Vector2(0.5f, 0.5f);
		rect.pivot = new Vector2(0.5f, 0.5f);
		rect.sizeDelta = size;
		rect.anchoredPosition = position;
	}

	private static void Stretch(RectTransform rect)
	{
		rect.anchorMin = Vector2.zero;
		rect.anchorMax = Vector2.one;
		rect.offsetMin = Vector2.zero;
		rect.offsetMax = Vector2.zero;
	}

	private static Color WithAlpha(Color color, float alpha)
	{
		color.a = alpha;
		return color;
	}
}
