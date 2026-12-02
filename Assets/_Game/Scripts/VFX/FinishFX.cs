using System.Collections;
using UnityEngine;

/// <summary>
/// Эффект достижения финиша: искры, вспышка экрана, микро-тряска и подсветка спрайта.
/// Вешается на префаб Finish (рядом с FinishTrigger и SpriteLoop).
/// </summary>
[RequireComponent(typeof(SpriteRenderer))]
public class FinishFX : MonoBehaviour
{
	[Header("Искры")]
	public Color sparkColor = new Color(0.27f, 1f, 0.61f, 1f); // #46FF9C
	public int sparkCount = 18;

	[Header("Вспышка экрана")]
	public Color flashColor = new Color(0.62f, 1f, 0.82f, 1f);
	public float flashDuration = 0.35f;
	[Range(0f, 1f)] public float flashAlpha = 0.4f;

	[Header("Камера")]
	public float shakePixels = 1.5f;
	public float shakeDuration = 0.25f;

	private SpriteRenderer _renderer;
	private Color _baseColor = Color.white;

	void Awake()
	{
		_renderer = GetComponent<SpriteRenderer>();
		_baseColor = _renderer.color;
	}

	void OnEnable() => FinishTrigger.OnFinishReached += Play;
	void OnDisable() => FinishTrigger.OnFinishReached -= Play;

	void Play()
	{
		SparkBurst.Spawn(transform.position, sparkCount, sparkColor, 2.5f, 7f, 0.55f);
		ScreenFlash.Instance?.Flash(flashColor, flashDuration, flashAlpha);
		CameraShake.Instance?.Shake(shakePixels, shakeDuration);

		StopAllCoroutines();
		StartCoroutine(WhitePulse());
	}

	IEnumerator WhitePulse()
	{
		const float duration = 0.3f;

		for (float t = 0f; t < duration; t += Time.deltaTime)
		{
			_renderer.color = Color.Lerp(Color.white, _baseColor, t / duration);
			yield return null;
		}

		_renderer.color = _baseColor;
	}
}
