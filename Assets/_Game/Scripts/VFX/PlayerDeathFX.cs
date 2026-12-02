using UnityEngine;

/// <summary>
/// Эффект смерти игрока: искры в точке столкновения, красная вспышка, тряска камеры.
/// Вешается на префаб Player (рядом с Player).
/// </summary>
[RequireComponent(typeof(Player))]
public class PlayerDeathFX : MonoBehaviour
{
	[Header("Искры")]
	public Color sparkColor = new Color(1f, 0.54f, 0.24f, 1f); // #FF8A3D
	public int sparkCount = 14;

	[Header("Вспышка экрана")]
	public Color flashColor = new Color(1f, 0.23f, 0.19f, 1f); // #FF3B30
	public float flashDuration = 0.18f;
	[Range(0f, 1f)] public float flashAlpha = 0.3f;

	[Header("Камера")]
	public float shakePixels = 2.5f;
	public float shakeDuration = 0.2f;

	private Player _player;

	void Awake()
	{
		_player = GetComponent<Player>();
	}

	void OnEnable() => _player.OnPlayerHit += Play;
	void OnDisable() => _player.OnPlayerHit -= Play;

	void Play()
	{
		SparkBurst.Spawn(transform.position, sparkCount, sparkColor, 2f, 6.5f, 0.5f, -20f);
		ScreenFlash.Instance?.Flash(flashColor, flashDuration, flashAlpha);
		CameraShake.Instance?.Shake(shakePixels, shakeDuration);
	}
}
