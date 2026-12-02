using System.Collections;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// Полноэкранная вспышка. Создаёт свой Canvas в рантайме — в сцене ничего добавлять не нужно.
/// Вешается на Main Camera или на Managers.
/// </summary>
public class ScreenFlash : MonoBehaviour
{
	public static ScreenFlash Instance { get; private set; }

	[Header("По умолчанию")]
	public Color color = new Color(1f, 0.23f, 0.19f, 1f);
	public float duration = 0.15f;
	[Range(0f, 1f)] public float maxAlpha = 0.4f;

	private Image _image;
	private Coroutine _routine;

	void Awake()
	{
		Instance = this;
		Build();
	}

	void OnDestroy()
	{
		if (Instance == this) Instance = null;
	}

	public void Flash() => Flash(color, duration, maxAlpha);

	public void Flash(Color flashColor, float flashDuration, float alpha)
	{
		if (_image == null) Build();
		if (_routine != null) StopCoroutine(_routine);
		_routine = StartCoroutine(FadeRoutine(flashColor, flashDuration, alpha));
	}

	IEnumerator FadeRoutine(Color flashColor, float flashDuration, float alpha)
	{
		Image image = _image;
		float t = 0f;

		while (t < flashDuration)
		{
			t += Time.deltaTime;
			float k = 1f - Mathf.Clamp01(t / flashDuration);
			image.color = new Color(flashColor.r, flashColor.g, flashColor.b, alpha * k * k);
			yield return null;
		}

		image.color = new Color(flashColor.r, flashColor.g, flashColor.b, 0f);
		_routine = null;
	}

	void Build()
	{
		var canvasGo = new GameObject("ScreenFlashCanvas");
		canvasGo.transform.SetParent(transform, false);

		var canvas = canvasGo.AddComponent<Canvas>();
		canvas.renderMode = RenderMode.ScreenSpaceOverlay;
		canvas.sortingOrder = 100;

		var imageGo = new GameObject("Flash");
		imageGo.transform.SetParent(canvasGo.transform, false);

		var rect = imageGo.AddComponent<RectTransform>();
		rect.anchorMin = Vector2.zero;
		rect.anchorMax = Vector2.one;
		rect.offsetMin = Vector2.zero;
		rect.offsetMax = Vector2.zero;

		_image = imageGo.AddComponent<Image>();
		_image.raycastTarget = false;
		_image.color = new Color(1f, 1f, 1f, 0f);
	}
}
