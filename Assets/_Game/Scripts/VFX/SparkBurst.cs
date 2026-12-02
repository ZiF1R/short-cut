using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// Взрыв пиксельных искр без партикл-системы и без материалов —
/// рисуется спрайтами, поэтому одинаково работает в WebGL и не ломает пиксель-арт.
/// </summary>
public class SparkBurst : MonoBehaviour
{
	private class Spark
	{
		public Transform tr;
		public SpriteRenderer sr;
		public Vector2 velocity;
		public float life;
		public float maxLife;
		public float scale;
		public Color color;
	}

	private const string DEFAULT_LAYER = "VFX";

	private static Sprite _pixel;

	private readonly List<Spark> _sparks = new List<Spark>();
	private float _gravity;
	private float _drag;

	/// <summary>Разовая вспышка искр. Объект удаляется сам.</summary>
	public static void Spawn(
		Vector3 position,
		int count,
		Color color,
		float minSpeed = 2f,
		float maxSpeed = 6f,
		float lifetime = 0.45f,
		float gravity = -18f,
		string sortingLayer = DEFAULT_LAYER,
		int sortingOrder = 2)
	{
		var go = new GameObject("Sparks");
		go.transform.position = position;

		var burst = go.AddComponent<SparkBurst>();
		burst.Init(count, color, minSpeed, maxSpeed, lifetime, gravity, sortingLayer, sortingOrder);
	}

	void Init(int count, Color color, float minSpeed, float maxSpeed, float lifetime, float gravity, string sortingLayer, int sortingOrder)
	{
		_gravity = gravity;
		_drag = 1.2f;

		Sprite sprite = PixelSprite();

		for (int i = 0; i < count; i++)
		{
			var go = new GameObject("Spark");
			go.transform.SetParent(transform, false);
			go.transform.position = transform.position;

			float scale = Random.Range(0.75f, 1.6f);
			go.transform.localScale = Vector3.one * scale;

			var sr = go.AddComponent<SpriteRenderer>();
			sr.sprite = sprite;
			sr.sortingLayerName = sortingLayer;
			sr.sortingOrder = sortingOrder;

			float angle = Random.Range(0f, Mathf.PI * 2f);
			float speed = Random.Range(minSpeed, maxSpeed);
			float sparkLife = lifetime * Random.Range(0.65f, 1.25f);

			_sparks.Add(new Spark
			{
				tr = go.transform,
				sr = sr,
				velocity = new Vector2(Mathf.Cos(angle), Mathf.Sin(angle)) * speed,
				life = sparkLife,
				maxLife = sparkLife,
				scale = scale,
				color = Color.Lerp(color, Color.white, Random.Range(0f, 0.35f))
			});
		}
	}

	void Update()
	{
		float dt = Time.deltaTime;
		bool alive = false;

		for (int i = 0; i < _sparks.Count; i++)
		{
			var s = _sparks[i];
			if (s.life <= 0f) continue;

			alive = true;
			s.life -= dt;

			s.velocity.y += _gravity * dt;
			s.velocity *= Mathf.Max(0f, 1f - _drag * dt);

			s.tr.position += (Vector3)(s.velocity * dt);

			float k = Mathf.Clamp01(s.life / Mathf.Max(0.0001f, s.maxLife));
			s.sr.color = new Color(s.color.r, s.color.g, s.color.b, k * k);
			s.tr.localScale = Vector3.one * (s.scale * Mathf.Lerp(0.35f, 1f, k));
		}

		if (!alive) Destroy(gameObject);
	}

	static Sprite PixelSprite()
	{
		if (_pixel != null) return _pixel;

		var tex = new Texture2D(2, 2, TextureFormat.RGBA32, false)
		{
			filterMode = FilterMode.Point,
			wrapMode = TextureWrapMode.Clamp
		};

		for (int y = 0; y < 2; y++)
			for (int x = 0; x < 2; x++)
				tex.SetPixel(x, y, Color.white);

		tex.Apply(false, true);
		_pixel = Sprite.Create(tex, new Rect(0f, 0f, 2f, 2f), new Vector2(0.5f, 0.5f), 16f);
		return _pixel;
	}
}
