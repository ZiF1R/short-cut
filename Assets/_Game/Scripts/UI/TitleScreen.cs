using System.Collections;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

public class TitleScreen : MonoBehaviour
{
	private const int SORTING_ORDER = 200;

	private static readonly Color BackgroundColor = new Color(0.024f, 0.040f, 0.034f, 0.82f);
	private static readonly Color PanelColor = new Color(0.043f, 0.071f, 0.061f, 0.98f);
	private static readonly Color FrameColor = new Color(0.2745f, 1f, 0.6118f, 1f);
	private static readonly Color TextColor = new Color(0.85f, 1f, 0.91f, 1f);
	private static readonly Color DimColor = new Color(0.38f, 0.60f, 0.48f, 1f);

	private static readonly Vector2 ReferenceResolution = new Vector2(320f, 200f);
	private static readonly Vector2 PanelSize = new Vector2(248f, 150f);

	private static bool _shownThisSession;
	private static TitleScreen _instance;

	private CanvasGroup _group;
	private TMP_Text _hint;

	private bool _leaving;
	private float _armedAt;

	/// <summary>Показать титул. Один раз за запуск приложения.</summary>
	public static void Show()
	{
		if (_shownThisSession || _instance != null) return;

		_shownThisSession = true;
		_instance = new GameObject("TitleScreen").AddComponent<TitleScreen>();
		_instance.Build();
	}

	private void OnDestroy()
	{
		if (_instance == this) _instance = null;
	}

	private void Build()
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
		_group.alpha = 1f;
		_group.interactable = false;
		_group.blocksRaycasts = true;

		var root = (RectTransform)transform;

		// затемнение поверх меню: PCB-фон чуть просвечивает, клики блокируются
		var background = CreateImage("Background", root, BackgroundColor);
		Stretch(background.rectTransform);
		background.raycastTarget = true;

		TMP_FontAsset font = ResolveFont();

		var panelImage = CreateImage("Panel", root, PanelColor);
		var panel = panelImage.rectTransform;
		SetRect(panel, PanelSize, Vector2.zero);
		panelImage.raycastTarget = true;

		AddFrame(panel, 0f, 1f, WithAlpha(FrameColor, 0.9f));
		AddFrame(panel, 3f, 1f, WithAlpha(FrameColor, 0.25f));

		// логотип
		var shortText = CreateText(panel, "Short", "SHORT", 24f, FrameColor, font);
		SetRect(shortText.rectTransform, new Vector2(220f, 26f), new Vector2(0f, 45f));
		shortText.alignment = TextAlignmentOptions.Center;
		shortText.characterSpacing = 2f;

		var cutText = CreateText(panel, "Cut", "CUT", 24f, FrameColor, font);
		SetRect(cutText.rectTransform, new Vector2(220f, 26f), new Vector2(0f, 21f));
		cutText.alignment = TextAlignmentOptions.Center;
		cutText.characterSpacing = 2f;

		// «разрез»: две линии дорожки и косой штрих между ними
		var cutLeft = CreateImage("CutLeft", panel, WithAlpha(FrameColor, 0.9f));
		SetRect(cutLeft.rectTransform, new Vector2(84f, 1f), new Vector2(-70f, 4f));
		var cutRight = CreateImage("CutRight", panel, WithAlpha(FrameColor, 0.9f));
		SetRect(cutRight.rectTransform, new Vector2(84f, 1f), new Vector2(70f, 4f));
		var slash = CreateImage("CutSlash", panel, WithAlpha(TextColor, 0.9f));
		SetRect(slash.rectTransform, new Vector2(14f, 1f), new Vector2(0f, 4f));
		slash.rectTransform.localRotation = Quaternion.Euler(0f, 0f, 45f);

		var subtitle = CreateText(panel, "Subtitle", "A PCB PUZZLE GAME", 5f, DimColor, font);
		SetRect(subtitle.rectTransform, new Vector2(220f, 12f), new Vector2(0f, -14f));
		subtitle.alignment = TextAlignmentOptions.Center;
		subtitle.characterSpacing = 1.5f;

		_hint = CreateText(panel, "Hint", "PRESS ENTER", 5f, DimColor, font);
		SetRect(_hint.rectTransform, new Vector2(220f, 10f), new Vector2(0f, -56f));
		_hint.alignment = TextAlignmentOptions.Center;
		_hint.characterSpacing = 1.5f;

		var version = CreateText(root, "Version", "v1.0", 4f, DimColor, font);
		SetRect(version.rectTransform, new Vector2(40f, 10f), new Vector2(148f, -92f));
		version.alignment = TextAlignmentOptions.Right;

		// снимаем выбор, чтобы Enter не нажал случайную кнопку меню под оверлеем
		if (EventSystem.current != null)
			EventSystem.current.SetSelectedGameObject(null);

		_armedAt = Time.unscaledTime + 0.35f;
	}

	private void Update()
	{
		if (_leaving) return;

		// мягкое мигание подсказки
		if (_hint != null)
		{
			float wave = 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 3f);
			_hint.color = WithAlpha(DimColor, Mathf.Lerp(0.35f, 0.9f, wave));
		}

		if (Time.unscaledTime < _armedAt) return;
		if (ConfirmPressed()) StartCoroutine(DismissRoutine());
	}

	private static bool ConfirmPressed()
	{
		var keyboard = Keyboard.current;
		if (keyboard != null && keyboard.anyKey.wasPressedThisFrame) return true;

		var mouse = Mouse.current;
		if (mouse != null && (mouse.leftButton.wasPressedThisFrame || mouse.rightButton.wasPressedThisFrame))
			return true;

		var pad = Gamepad.current;
		if (pad != null && (pad.aButton.wasPressedThisFrame || pad.startButton.wasPressedThisFrame))
			return true;

		return false;
	}

	private IEnumerator DismissRoutine()
	{
		_leaving = true;

		AudioManager audio = FindAnyObjectByType<AudioManager>();
		if (audio != null)
		{
			audio.UnlockAudio();
			audio.PlaySfx(AudioManager.Sfx.UiClick);
		}

		const float duration = 0.3f;
		float t = 0f;

		while (t < duration)
		{
			t += Time.unscaledDeltaTime;
			_group.alpha = 1f - Mathf.Clamp01(t / duration);
			yield return null;
		}

		Destroy(gameObject);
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

	/// <summary>Прямоугольная рамка по краям родителя: inset — отступ, thickness — толщина.</summary>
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
