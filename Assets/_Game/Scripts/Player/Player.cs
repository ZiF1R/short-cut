using Assets.Game.Scripts.Managers;
using Assets.Game.Scripts.PlayerNamespace;
using System;
using System.Collections;
using UnityEngine;

[RequireComponent(typeof(PlayerTrigger))]
public class Player : MonoBehaviour
{
	[Header("References")]
	public Rigidbody2D PlayerRb;

	[Header("Movement settings")]
	public float Speed = 10f;
	public LayerMask WallLayer;

	private InputManager _input;
	private PlayerTrigger _trigger;
	private PlayerTrail _trail;
	private SpriteRenderer _renderer;
	public event Action OnPlayerHit;

	private Vector3 _startPosition;
	private Color _baseColor;
	private Vector3 _baseScale;

	private Coroutine _moveRoutine;
	private Coroutine _deathRoutine;

	private Vector2 _currentDirection = Vector2.zero;
	private Vector2 _targetPosition = Vector2.zero;
	private bool CanMove => !_disabled && !_frozen && _hasInput && _currentDirection == Vector2.zero;
	private bool _isMoving = false;
	private bool _disabled = false;
	private bool _hasTarget = false;
	private bool _hasInput = false;

	private const float MAX_LEVEL_DISTANCE = 20f;
	private const float DISTANCE_PRECISION = 0.01f;

	private bool _frozen;

	void Start()
	{
		if (ManagersRoot.Instance != null) _input = ManagersRoot.Instance.Input;

		_trigger = GetComponent<PlayerTrigger>();
		_trigger.OnObstacleHit += OnObstacleHit;
		_trail = GetComponent<PlayerTrail>();
		_renderer = GetComponent<SpriteRenderer>();

		_startPosition = transform.position;
		_baseColor = _renderer.color;
		_baseScale = transform.localScale;

		_disabled = false;

		if (_trail != null) _trail.Clear();

		FinishTrigger.OnFinishReached += HandleFinishReached;
	}

	private void OnDestroy()
	{
		if (_trigger != null) _trigger.OnObstacleHit -= OnObstacleHit;
		FinishTrigger.OnFinishReached -= HandleFinishReached;
	}

	void Update()
	{
		_hasInput = GetSnappedInput(_input.Movement) != Vector2Int.zero;

		if (CanMove) InitMove();
		else if (!_disabled && !_frozen && _hasTarget && !_isMoving)
			_moveRoutine = StartCoroutine(MoveRoutine());
		else if (!_hasTarget && _currentDirection != Vector2.zero) EndMove();
	}

	private Vector2Int GetSnappedInput(Vector2 rawInput)
	{
		Vector2Int snapped = Vector2Int.zero;
		const float deadzone = 0.3f;

		if (Mathf.Abs(rawInput.x) > Mathf.Abs(rawInput.y))
		{
			if (Mathf.Abs(rawInput.x) > deadzone)
				snapped.x = (int)Mathf.Sign(rawInput.x);
		}
		else
		{
			if (Mathf.Abs(rawInput.y) > deadzone)
				snapped.y = (int)Mathf.Sign(rawInput.y);
		}

		return snapped;
	}

	public void SetFrozen(bool value)
	{
		_frozen = value;
	}

	void InitMove()
	{
		_currentDirection = GetSnappedInput(_input.Movement);
		(_hasTarget, _targetPosition) = GetClosestWallPosition();
	}

	void EndMove()
	{
		_isMoving = false;
		_hasTarget = false;
		_currentDirection = Vector2.zero;
		_targetPosition = Vector2.zero;
	}

	(bool success, Vector2 target) GetClosestWallPosition()
	{
		RaycastHit2D hit = Physics2D.Raycast(transform.position, _currentDirection, MAX_LEVEL_DISTANCE, WallLayer);

		if (hit.collider != null)
		{
			int cellsToMove = Mathf.FloorToInt(hit.distance);

			if (cellsToMove == 0)
				return (false, Vector2.zero);

			return (true, (Vector2)transform.position + (_currentDirection * cellsToMove));
		}

		return (false, Vector2.zero);
	}

	IEnumerator MoveRoutine()
	{
		_isMoving = true;
		ManagersRoot.Instance?.Audio?.PlaySfx(AudioManager.Sfx.MoveSlide);

		while (_hasTarget &&
			   Vector2.Distance(transform.position, _targetPosition) > DISTANCE_PRECISION)
		{
			Vector2 nextPosition = Vector2.MoveTowards(
				transform.position, _targetPosition, Speed * Time.deltaTime);
			PlayerRb.MovePosition(nextPosition);
			yield return null;
		}

		// если движение отменили снаружи (рестарт), не телепортируем к обнулённой цели
		if (_hasTarget)
		{
			PlayerRb.MovePosition(_targetPosition);
			ManagersRoot.Instance?.Audio?.PlaySfx(AudioManager.Sfx.WallHit);
			EndMove();
		}

		_moveRoutine = null;
	}

	void StopMovement()
	{
		if (_moveRoutine != null)
		{
			StopCoroutine(_moveRoutine);
			_moveRoutine = null;
		}

		EndMove();
	}

	void OnObstacleHit()
	{
		if (_disabled) return;

		StopMovement();

		_disabled = true;
		ManagersRoot.Instance?.Audio?.PlaySfx(AudioManager.Sfx.Death);
		OnPlayerHit?.Invoke();

		_deathRoutine = StartCoroutine(DeathEffect());
	}

	void HandleFinishReached()
	{
		_disabled = true;
		StopMovement();

		if (_trail != null) _trail.SetEmitting(false);
	}

	/// <summary>
	/// Рестарт кнопкой: вернуть игрока на старт, не перезагружая уровень.
	/// Останавливает только свои корутины (движение/смерть), остальные эффекты не трогает.
	/// </summary>
	public void ResetPosition()
	{
		StopMovement();
		StopDeathEffect();
		ApplyReset();

		_disabled = false;

		if (_trail != null) _trail.SetEmitting(true);

		// _frozen не трогаем: если игрок заморожен интро, пусть интро его и разморозит
	}

	void StopDeathEffect()
	{
		if (_deathRoutine != null)
		{
			StopCoroutine(_deathRoutine);
			_deathRoutine = null;
		}
	}

	/// <summary>
	/// Общая часть: телепорт и восстановление визуала.
	/// Корутины не останавливает — можно вызывать из DeathEffect.
	/// </summary>
	void ApplyReset()
	{
		EndMove();

		PlayerRb.position = _startPosition;
		PlayerRb.linearVelocity = Vector2.zero;

		_renderer.color = _baseColor;
		transform.localScale = _baseScale;

		if (_trail != null) _trail.Clear();
	}

	IEnumerator DeathEffect()
	{
		Color baseColor = _baseColor;
		Vector3 baseScale = _baseScale;

		if (_trail != null) _trail.SetEmitting(false);

		// смерть: красная пульсация + сжатие
		const float deathDuration = 0.35f;

		for (float t = 0; t < deathDuration; t += Time.deltaTime)
		{
			float k = Mathf.Clamp01(t / deathDuration);
			float ping = Mathf.PingPong(t * 14f, 1f);
			_renderer.color = Color.Lerp(Color.red, baseColor, ping);
			transform.localScale = baseScale * Mathf.Lerp(1f, 0.15f, k);
			yield return null;
		}

		_renderer.color = baseColor;

		ApplyReset();

		// возрождение: короткое «вырастание» на старте
		const float spawnDuration = 0.12f;

		for (float t = 0; t < spawnDuration; t += Time.deltaTime)
		{
			transform.localScale = baseScale * Mathf.Lerp(0.35f, 1f, t / spawnDuration);
			yield return null;
		}

		transform.localScale = baseScale;

		if (_trail != null) _trail.SetEmitting(true);

		_disabled = false;
		_deathRoutine = null;
	}
}
