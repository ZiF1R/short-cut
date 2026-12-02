using System.Collections;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// Подсветка игрока и финиша в начале уровня.
/// Визуальный ghost-пульс 1x -> peak -> 1x + подписи над объектами.
/// Логические объекты не масштабируются: коллайдеры и TrailRenderer не трогаются.
/// </summary>
public class LevelSpotlight : MonoBehaviour
{
	[Header("Пульс")]
	public float pulseDuration = 0.65f;
	public float playerPeak = 2.5f;
	public float finishPeak = 2.5f;
	public float finishDelay = 0.12f;
	public Color playerColor = new Color(0.75f, 0.99f, 1f, 0.55f);
	public Color finishColor = new Color(0.27f, 1f, 0.61f, 0.55f);

	[Header("Подписи")]
	public string playerLabel = "YOU";
	public string finishLabel = "EXIT";
	public float labelFontSize = 8f;
	public float labelOffset = 12f;
	public float labelFadeIn = 0.15f;
	public float labelHold = 1.6f;
	public float labelFadeOut = 0.3f;
	public float labelEdgeMargin = 4f;
	public int labelSortingOrder = 150;
	public Vector2 labelReferenceResolution = new Vector2(320f, 200f);

	private Camera _camera;

	void Awake()
	{
		_camera = GetComponent<Camera>();
		if (_camera == null) _camera = Camera.main;
	}

	public IEnumerator Play(Transform player, Transform finish, float startDelay, TMP_FontAsset font)
	{
		if (player == null || finish == null) yield break;

		if (startDelay > 0f)
			yield return new WaitForSecondsRealtime(startDelay);

		// 1. пульс
		StartCoroutine(Ping(player, playerPeak, pulseDuration, playerColor));
		StartCoroutine(PingDelayed(finish, finishDelay, finishPeak, pulseDuration, finishColor));

		// 2. подписи
		if (font == null || font.material == null) yield break;

		var canvasGo = new GameObject("LevelSpotlightCanvas");
		var canvas = canvasGo.AddComponent<Canvas>();
		canvas.renderMode = RenderMode.ScreenSpaceOverlay;
		canvas.sortingOrder = labelSortingOrder;

		var scaler = canvasGo.AddComponent<CanvasScaler>();
		scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
		scaler.referenceResolution = labelReferenceResolution;
		scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
		scaler.matchWidthOrHeight = 0.5f;

		var group = canvasGo.AddComponent<CanvasGroup>();
		group.alpha = 0f;
		group.blocksRaycasts = false;
		group.interactable = false;

		var canvasRect = canvasGo.GetComponent<RectTransform>();

		var you = CreateLabel(canvasRect, playerLabel, Opaque(playerColor), font, out Material youMat);
		var exit = CreateLabel(canvasRect, finishLabel, Opaque(finishColor), font, out Material exitMat);

		Vector3 playerStart = player.position;
		float t = 0f;
		float canDismissAt = Mathf.Min(pulseDuration, 0.9f);
		bool dismissed = false;

		while (!dismissed)
		{
			t += Time.unscaledDeltaTime;
			group.alpha = Mathf.Clamp01(t / Mathf.Max(0.0001f, labelFadeIn));

			PlaceLabel(canvasRect, you, player.position);
			PlaceLabel(canvasRect, exit, finish.position);

			// подписи не «прилипают» к уехавшему игроку
			bool moved = (player.position - playerStart).sqrMagnitude > 0.0025f;
			if (t > canDismissAt && moved) dismissed = true;
			if (t > canDismissAt + labelHold) dismissed = true;

			yield return null;
		}

		for (float fade = 0f; fade < labelFadeOut; fade += Time.unscaledDeltaTime)
		{
			group.alpha = 1f - Mathf.Clamp01(fade / Mathf.Max(0.0001f, labelFadeOut));
			PlaceLabel(canvasRect, you, player.position);
			PlaceLabel(canvasRect, exit, finish.position);
			yield return null;
		}

		Destroy(canvasGo);
		Destroy(youMat);
		Destroy(exitMat);
	}

	IEnumerator PingDelayed(Transform target, float delay, float peak, float duration, Color color)
	{
		if (delay > 0f) yield return new WaitForSecondsRealtime(delay);
		yield return Ping(target, peak, duration, color);
	}

	IEnumerator Ping(Transform target, float peak, float duration, Color color)
	{
		var sr = target.GetComponent<SpriteRenderer>();
		if (sr == null || sr.sprite == null) yield break;

		var go = new GameObject("SpotlightPing");
		go.layer = target.gameObject.layer;
		go.transform.SetParent(target, false);

		var ghost = go.AddComponent<SpriteRenderer>();
		ghost.sprite = sr.sprite;
		ghost.sharedMaterial = sr.sharedMaterial;
		ghost.sortingLayerID = sr.sortingLayerID;
		ghost.sortingOrder = sr.sortingOrder + 1;
		ghost.flipX = sr.flipX;
		ghost.flipY = sr.flipY;
		ghost.color = color;

		float baseAlpha = color.a;
		float safeDuration = Mathf.Max(0.0001f, duration);

		for (float t = 0f; t < duration; t += Time.unscaledDeltaTime)
		{
			float k = Mathf.Clamp01(t / safeDuration);
			float scale = Mathf.Lerp(1f, peak, Mathf.Sin(k * Mathf.PI)); // 1 -> peak -> 1
			go.transform.localScale = new Vector3(scale, scale, 1f);
			ghost.color = new Color(color.r, color.g, color.b, baseAlpha * (1f - k * k));
			yield return null;
		}

		Destroy(go);
	}

	TMP_Text CreateLabel(RectTransform parent, string text, Color color, TMP_FontAsset font, out Material material)
	{
		var go = new GameObject(text + "Label");
		go.transform.SetParent(parent, false);

		var rect = go.AddComponent<RectTransform>();
		rect.anchorMin = new Vector2(0.5f, 0.5f);
		rect.anchorMax = new Vector2(0.5f, 0.5f);
		rect.pivot = new Vector2(0.5f, 0.5f);
		rect.sizeDelta = new Vector2(120f, 24f);

		var label = go.AddComponent<TextMeshProUGUI>();
		label.font = font;
		label.fontSize = labelFontSize;
		label.text = text;
		label.color = color;
		label.alignment = TextAlignmentOptions.Center;
		label.textWrappingMode = TextWrappingModes.NoWrap;
		label.overflowMode = TextOverflowModes.Overflow;
		label.raycastTarget = false;
		label.enableAutoSizing = false;

		// отдельный материал, чтобы outline не уехал в общий материал шрифта
		material = new Material(font.material);
		material.EnableKeyword("OUTLINE_ON");
		material.SetFloat("_OutlineWidth", 0.2f);
		material.SetColor("_OutlineColor", new Color(0f, 0f, 0f, 0.9f));
		label.fontMaterial = material;

		label.ForceMeshUpdate();
		return label;
	}

	void PlaceLabel(RectTransform canvasRect, TMP_Text label, Vector3 worldPosition)
	{
		if (_camera == null) return;

		Vector3 screenPoint = _camera.WorldToScreenPoint(worldPosition);
		if (screenPoint.z < 0f) return;

		if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(
				canvasRect, screenPoint, null, out Vector2 local)) return;

		Rect rect = canvasRect.rect;
		Vector2 p = local - rect.center;
		float halfW = rect.width * 0.5f;
		float halfH = rect.height * 0.5f;

		float labelHalfW = label.preferredWidth * 0.5f;
		float labelHalfH = label.preferredHeight * 0.5f;
		float margin = labelEdgeMargin;

		float aboveY = p.y + labelOffset + labelHalfH;
		float belowY = p.y - labelOffset - labelHalfH;
		float y = aboveY <= halfH - margin ? aboveY : belowY;

		p.x = Mathf.Clamp(p.x, -halfW + labelHalfW + margin, halfW - labelHalfW - margin);
		p.y = Mathf.Clamp(y, -halfH + labelHalfH + margin, halfH - labelHalfH - margin);

		label.rectTransform.anchoredPosition = p;
	}

	static Color Opaque(Color color) => new Color(color.r, color.g, color.b, 1f);
}
