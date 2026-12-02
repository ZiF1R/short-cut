using UnityEngine;

/// <summary>
/// Микро-тряска камеры. Смещение квантуется по пикселям (1/PPU), чтобы картинка оставалась пиксельно чёткой.
/// Вешается на Main Camera.
/// </summary>
public class CameraShake : MonoBehaviour
{
	public static CameraShake Instance { get; private set; }

	[Tooltip("Должно совпадать с Pixel Perfect Camera → Assets Pixels Per Unit")]
	public float pixelsPerUnit = 16f;

	private Vector3 _basePosition;
	private float _time;
	private float _duration;
	private float _magnitude;

	void Awake()
	{
		Instance = this;
	}

	void OnDestroy()
	{
		if (Instance == this) Instance = null;
	}

	/// <param name="magnitude">Амплитуда в пикселях экрана.</param>
	/// <param name="duration">Длительность в секундах.</param>
	public void Shake(float magnitude, float duration)
	{
		if (!enabled || duration <= 0f) return;

		if (_time <= 0f) _basePosition = transform.localPosition;

		_magnitude = Mathf.Max(_magnitude, magnitude);
		_duration = Mathf.Max(_duration, duration);
		_time = Mathf.Max(_time, duration);
	}

	void LateUpdate()
	{
		if (_time <= 0f) return;

		_time -= Time.deltaTime;

		if (_time <= 0f)
		{
			_time = 0f;
			_magnitude = 0f;
			_duration = 0f;
			transform.localPosition = _basePosition;
			return;
		}

		float k = Mathf.Clamp01(_time / _duration);
		float amp = _magnitude * k * k;
		float x = Snap(Random.Range(-amp, amp));
		float y = Snap(Random.Range(-amp, amp));

		transform.localPosition = _basePosition + new Vector3(x, y, 0f);
	}

	float Snap(float pixels)
	{
		if (pixelsPerUnit <= 0f) return pixels;
		return Mathf.Round(pixels * pixelsPerUnit) / pixelsPerUnit;
	}
}
