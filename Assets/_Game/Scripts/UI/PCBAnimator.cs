using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class PCBAnimator : MonoBehaviour
{
	[Header("Источник путей")]
	public PCBBackgroundGenerator generator;

	[Header("Бегущие импульсы")]
	public Color runnerColor = new Color(0.5f, 1f, 1f, 1f);
	public float runnerSize = 0.35f;
	public float runnerSpeed = 3.5f;
	public float spawnMinDelay = 0.8f;
	public float spawnMaxDelay = 2.5f;
	public int maxConcurrentRunners = 4;
	public int runnerSortingOrder = 10;

	private Sprite glowSprite;
	private int activeRunners;
	private float nextSpawn;

	[System.Obsolete]
	void Start()
	{
		glowSprite = MakeGlowSprite();

		// пульсация горячих дорожек
		var hots = FindObjectsByType<HotTrace>(FindObjectsSortMode.None);
		foreach (var h in hots)
		{
			var sr = h.GetComponentInChildren<SpriteRenderer>();
			if (sr == null) continue;
			var pulse = h.gameObject.AddComponent<PCBGlowPulse>();
			pulse.target = sr;
			pulse.phaseOffset = Random.Range(0f, Mathf.PI * 2f);
			pulse.speed = Random.Range(0.8f, 2.2f);
		}

		nextSpawn = Time.time + 1f;
	}

	void Update()
	{
		if (generator == null || generator.TracePaths.Count == 0) return;
		if (activeRunners >= maxConcurrentRunners) return;

		if (Time.time >= nextSpawn)
		{
			TrySpawnRunner();
			nextSpawn = Time.time + Random.Range(spawnMinDelay, spawnMaxDelay);
		}
	}

	void TrySpawnRunner()
	{
		// до 5 попыток найти подходящий путь
		for (int tries = 0; tries < 5; tries++)
		{
			var path = generator.TracePaths[Random.Range(0, generator.TracePaths.Count)];
			if (path.Count < 2) continue;

			float len = 0f;
			for (int i = 1; i < path.Count; i++) len += Vector2.Distance(path[i - 1], path[i]);
			if (len < 1.5f) continue;

			var go = new GameObject("Runner");
			go.transform.SetParent(transform);
			var sr = go.AddComponent<SpriteRenderer>();
			sr.sprite = glowSprite;
			sr.color = runnerColor;
			sr.sortingOrder = runnerSortingOrder;
			go.transform.localScale = Vector3.one * runnerSize;
			go.transform.position = path[0];

			activeRunners++;
			StartCoroutine(RunPath(go, path));
			return;
		}
	}

	IEnumerator RunPath(GameObject runner, List<Vector2> path)
	{
		for (int i = 1; i < path.Count; i++)
		{
			Vector2 a = path[i - 1];
			Vector2 b = path[i];
			float segLen = Vector2.Distance(a, b);
			float dur = segLen / Mathf.Max(0.01f, runnerSpeed);
			float elapsed = 0f;
			while (elapsed < dur)
			{
				elapsed += Time.deltaTime;
				float k = Mathf.Clamp01(elapsed / dur);
				runner.transform.position = Vector2.Lerp(a, b, k);
				yield return null;
			}
		}
		activeRunners--;
		Destroy(runner);
	}

	// Мягкая круглая точка вместо квадрата
	static Sprite MakeGlowSprite()
	{
		int size = 32;
		var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
		tex.wrapMode = TextureWrapMode.Clamp;
		for (int y = 0; y < size; y++)
			for (int x = 0; x < size; x++)
			{
				float dx = (x - size * 0.5f) / (size * 0.5f);
				float dy = (y - size * 0.5f) / (size * 0.5f);
				float d = Mathf.Sqrt(dx * dx + dy * dy);
				float a = Mathf.Clamp01(1f - d);
				a *= a;
				tex.SetPixel(x, y, new Color(1f, 1f, 1f, a));
			}
		tex.Apply();
		return Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f), size);
	}
}
