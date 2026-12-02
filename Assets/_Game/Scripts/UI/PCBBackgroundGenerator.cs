using System.Collections.Generic;
using UnityEngine;

public class PCBBackgroundGenerator : MonoBehaviour
{
	[Header("Генерация")]
	public int seed = 12345;
	[Range(0, 200)] public int traceCount = 50;
	[Range(0, 50)] public int chipCount = 10;
	[Range(0, 300)] public int padCount = 80;

	[Header("Область (должна покрывать экран камеры)")]
	public Vector2 areaSize = new Vector2(22f, 14f);

	[Header("Цвета дорожек / чипов / площадок")]
	public Color traceColor = new Color(0.10f, 0.18f, 0.28f, 1f);
	public Color chipColor = new Color(0.06f, 0.10f, 0.09f, 1f);
	public Color padColor = new Color(0.15f, 0.25f, 0.35f, 1f);

	[Header("Горячие (пульсирующие) дорожки")]
	[Range(0f, 1f)] public float hotTraceChance = 0.25f;
	public Color hotTraceColor = new Color(0.20f, 0.60f, 0.80f, 1f);

	[Header("Сортировка")]
	public int sortingOrder = -50;

	// СЮДА сохраняем пути — пригодится для бегущих огоньков
	[System.NonSerialized] public List<List<Vector2>> TracePaths = new List<List<Vector2>>();

	private static Sprite whiteSprite;
	private Transform parent;

	void Start()
	{
		if (whiteSprite == null) whiteSprite = MakeWhiteSprite();
		TracePaths.Clear();

		parent = new GameObject("PCB_Content").transform;
		parent.SetParent(transform);
		parent.localPosition = Vector3.zero;

		Random.InitState(seed);

		for (int i = 0; i < traceCount; i++) CreateTrace();
		//for (int i = 0; i < chipCount; i++) CreateChip();
		for (int i = 0; i < padCount; i++) CreatePad();
	}

	void CreateTrace()
	{
		Vector2 current = RandomPoint();
		int segments = Random.Range(2, 5);
		float thickness = Random.Range(0.015f, 0.04f);
		bool isHot = Random.value < hotTraceChance;
		Color c = isHot ? hotTraceColor : traceColor;

		// копим точки пути для бегущего огонька
		var path = new List<Vector2> { current };
		Transform traceRoot = new GameObject(isHot ? "HotTrace" : "Trace").transform;
		traceRoot.SetParent(parent);

		if (isHot) traceRoot.gameObject.AddComponent<HotTrace>();

		for (int i = 0; i < segments; i++)
		{
			Vector2 dir = (i % 2 == 0) ? Vector2.right : Vector2.up;
			if (Random.value < 0.5f) dir = -dir;

			float length = Random.Range(0.5f, 3f);
			Vector2 next = current + dir * length;

			CreateQuad(traceRoot, current, next, thickness, c);
			current = next;
			path.Add(next);
		}

		TracePaths.Add(path);
	}

	void CreateChip()
	{
		var go = new GameObject("Chip");
		go.transform.SetParent(parent);
		go.transform.position = RandomPoint();
		float w = Random.Range(0.4f, 1.4f);
		float h = Random.Range(0.4f, 1.4f);
		go.transform.localScale = new Vector3(w, h, 1f);

		var sr = go.AddComponent<SpriteRenderer>();
		sr.sprite = whiteSprite;
		sr.color = chipColor;
		sr.sortingOrder = sortingOrder;
	}

	void CreatePad()
	{
		var go = new GameObject("Pad");
		go.transform.SetParent(parent);
		go.transform.position = RandomPoint();
		float s = Random.Range(0.05f, 0.14f);
		go.transform.localScale = new Vector3(s, s, 1f);

		var sr = go.AddComponent<SpriteRenderer>();
		sr.sprite = whiteSprite;
		sr.color = padColor;
		sr.sortingOrder = sortingOrder;
	}

	void CreateQuad(Transform root, Vector2 a, Vector2 b, float thickness, Color color)
	{
		var go = new GameObject("Seg");
		go.transform.SetParent(root);

		Vector2 center = (a + b) * 0.5f;
		Vector2 diff = b - a;
		float length = diff.magnitude;
		float angle = Mathf.Atan2(diff.y, diff.x) * Mathf.Rad2Deg;

		go.transform.position = center;
		go.transform.rotation = Quaternion.Euler(0, 0, angle);
		go.transform.localScale = new Vector3(length, thickness, 1f);

		var sr = go.AddComponent<SpriteRenderer>();
		sr.sprite = whiteSprite;
		sr.color = color;
		sr.sortingOrder = sortingOrder;
	}

	Vector2 RandomPoint() => new Vector2(
		Random.Range(-areaSize.x * 0.5f, areaSize.x * 0.5f),
		Random.Range(-areaSize.y * 0.5f, areaSize.y * 0.5f)
	);

	static Sprite MakeWhiteSprite()
	{
		var tex = new Texture2D(1, 1);
		tex.SetPixel(0, 0, Color.white);
		tex.Apply();
		return Sprite.Create(tex, new Rect(0, 0, 1, 1), new Vector2(0.5f, 0.5f), 1f);
	}
}
