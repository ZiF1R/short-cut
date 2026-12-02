using System;
using System.Collections;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

public class ScreenTransition : MonoBehaviour
{
	[Header("Fade Settings")]
	public float fadeInDuration = 0.35f;
	public float fadeOutDuration = 0.3f;

	[Header("Title Settings")]
	public bool showTitle = true;
	public float titleDelay = 0.1f;
	public float titleFadeIn = 0.25f;
	public float titleHold = 1.0f;
	public float titleFadeOut = 0.3f;
	public TMP_FontAsset font;
	public int fontSize = 16;
	public Vector2 titleOffset = new Vector2(0f, 24f);

	[Header("Visual Settings")]
	public Color canvasColor = Color.black;
	public Color textColor = Color.white;
	public int sortingOrder = 200;


	public bool IsBusy { get; private set; }

	public event Action OnIntroFinished;
	public event Action OnFadeOutFinished;
	public event Action OnFadeInFinished;

	private Canvas _canvas;
	private Image _fadeImage;
	private TextMeshProUGUI _titleText;
	private Coroutine _running;

	void Awake()
	{
		BuildUI();
		SetFadeAlpha(0f);
		SetTitleAlpha(0f);
	}

	void BuildUI()
	{
		var canvasGo = new GameObject("TransitionCanvas");
		canvasGo.transform.SetParent(transform, false);

		_canvas = canvasGo.AddComponent<Canvas>();
		_canvas.renderMode = RenderMode.ScreenSpaceOverlay;
		_canvas.sortingOrder = sortingOrder;

		var scaler = canvasGo.AddComponent<CanvasScaler>();
		scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
		scaler.referenceResolution = new Vector2(320f, 200f);
		scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
		scaler.matchWidthOrHeight = 0.5f;

		// шторка
		var fadeGo = new GameObject("Fade");
		fadeGo.transform.SetParent(canvasGo.transform, false);
		var fadeRect = fadeGo.AddComponent<RectTransform>();
		fadeRect.anchorMin = Vector2.zero;
		fadeRect.anchorMax = Vector2.one;
		fadeRect.offsetMin = Vector2.zero;
		fadeRect.offsetMax = Vector2.zero;

		_fadeImage = fadeGo.AddComponent<Image>();
		_fadeImage.raycastTarget = false;
		_fadeImage.color = canvasColor;

		// титр
		var titleGo = new GameObject("Title");
		titleGo.transform.SetParent(canvasGo.transform, false);
		var titleRect = titleGo.AddComponent<RectTransform>();
		titleRect.anchorMin = new Vector2(0.5f, 0.5f);
		titleRect.anchorMax = new Vector2(0.5f, 0.5f);
		titleRect.pivot = new Vector2(0.5f, 0.5f);
		titleRect.anchoredPosition = titleOffset;
		titleRect.sizeDelta = new Vector2(300f, 40f);

		_titleText = titleGo.AddComponent<TextMeshProUGUI>();
		if (font != null)
		{
			_titleText.font = font;
			_titleText.fontSharedMaterial = font.material;
		}
		_titleText.fontSize = fontSize;
		_titleText.alignment = TextAlignmentOptions.Center;
		_titleText.raycastTarget = false;
		_titleText.text = string.Empty;
		_titleText.color = WithAlpha(textColor, 0f);
	}

	public Coroutine PlayIntro(string title = null)
	{
		StopRunning();

		SetFadeAlpha(1f);

		bool hasTitle = showTitle && !string.IsNullOrEmpty(title);
		_titleText.text = hasTitle ? title : string.Empty;
		SetTitleAlpha(0f);

		_running = StartCoroutine(IntroRoutine(hasTitle));
		return _running;
	}

	public Coroutine FadeOut(float duration = -1f)
	{
		StopRunning();
		if (duration < 0f) duration = fadeOutDuration;
		_running = StartCoroutine(FadeRoutine(1f, duration, OnFadeOutFinished));
		return _running;
	}

	public Coroutine FadeIn(float duration = -1f)
	{
		StopRunning();
		if (duration < 0f) duration = fadeInDuration;
		_running = StartCoroutine(FadeRoutine(0f, duration, OnFadeInFinished));
		return _running;
	}

	public void SetBlack(bool black)
	{
		StopRunning();
		SetFadeAlpha(black ? 1f : 0f);
		SetTitleAlpha(0f);
	}

	IEnumerator IntroRoutine(bool hasTitle)
	{
		IsBusy = true;
		SetFadeAlpha(1f);
		SetTitleAlpha(0f);

		float titleEnd = hasTitle
			? titleDelay + titleFadeIn + titleHold + titleFadeOut
			: 0f;

		float total = Mathf.Max(fadeInDuration, titleEnd);
		float t = 0f;

		while (t < total)
		{
			t += Time.unscaledDeltaTime;

			SetFadeAlpha(1f - Mathf.Clamp01(t / Mathf.Max(0.0001f, fadeInDuration)));

			if (hasTitle) SetTitleAlpha(TitleAlpha(t));

			yield return null;
		}

		SetFadeAlpha(0f);
		SetTitleAlpha(0f);
		IsBusy = false;
		_running = null;
		OnIntroFinished?.Invoke();
	}

	IEnumerator FadeRoutine(float targetAlpha, float duration, Action onFinished)
	{
		IsBusy = true;
		SetTitleAlpha(0f);

		duration = Mathf.Max(0.0001f, duration);
		float startAlpha = _fadeImage.color.a;
		float t = 0f;

		while (t < duration)
		{
			t += Time.unscaledDeltaTime;
			SetFadeAlpha(Mathf.Lerp(startAlpha, targetAlpha, Mathf.Clamp01(t / duration)));
			yield return null;
		}

		SetFadeAlpha(targetAlpha);
		IsBusy = false;
		_running = null;
		onFinished?.Invoke();
	}

	float TitleAlpha(float t)
	{
		float appearStart = titleDelay;
		float appearEnd = appearStart + titleFadeIn;
		float holdEnd = appearEnd + titleHold;
		float end = holdEnd + titleFadeOut;

		if (t <= appearStart) return 0f;
		if (t < appearEnd) return (t - appearStart) / Mathf.Max(0.0001f, titleFadeIn);
		if (t < holdEnd) return 1f;
		if (t < end) return 1f - (t - holdEnd) / Mathf.Max(0.0001f, titleFadeOut);
		return 0f;
	}

	void StopRunning()
	{
		if (_running != null)
		{
			StopCoroutine(_running);
			_running = null;
		}
		IsBusy = false;
	}

	void SetFadeAlpha(float alpha) => _fadeImage.color = WithAlpha(canvasColor, alpha);
	void SetTitleAlpha(float alpha) => _titleText.color = WithAlpha(textColor, alpha);

	static Color WithAlpha(Color color, float alpha)
	{
		color.a = alpha;
		return color;
	}
}
