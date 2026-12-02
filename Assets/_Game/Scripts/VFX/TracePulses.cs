using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Tilemaps;

/// <summary>
/// Бегущие огоньки по медным дорожкам Ground-тайлмапа.
/// Связи берутся из имён спрайтов (path-horizontal, path-*-corner, path-triple-*, path-cross).
/// </summary>
public class TracePulses : MonoBehaviour
{
	[Header("Ссылки")]
	public Tilemap ground;
	public string sortingLayer = "Ground";
	public int sortingOrder = 1;

	[Header("Импульс")]
	public Color color = new Color(0.75f, 0.97f, 1f, 1f);
	public float speed = 3.5f;          // клеток в секунду
	public float spawnInterval = 0.8f;
	public int maxPulses = 4;
	public int minSteps = 4;
	public int maxSteps = 10;

	private const int L = 1, R = 2, T = 4, B = 8;

	private readonly Dictionary<Vector3Int, int> _masks = new Dictionary<Vector3Int, int>();
	private readonly List<Vector3Int> _cells = new List<Vector3Int>();
	private readonly List<Pulse> _pulses = new List<Pulse>();

	private Sprite _glowSprite;
	private float _nextSpawn;

	private class Pulse
	{
		public GameObject go;
		public SpriteRenderer sr;
		public Vector3Int cell;
		public Vector3Int toCell;
		public Vector3 pos;
		public Vector3 to;
		public int moveBit;
		public int stepsLeft;
		public bool fading;
		public float fade;
	}

	void Awake()
	{
		if (ground == null) ground = GetComponent<Tilemap>();
		_glowSprite = MakeGlowSprite();
	}

	void Start()
	{
		BuildGraph();
		_nextSpawn = Time.time + 0.5f;
	}

	void BuildGraph()
	{
		_masks.Clear();
		_cells.Clear();

		if (ground == null)
		{
			Debug.LogWarning("TracePulses: не назначен Tilemap");
			return;
		}

		foreach (var pos in ground.cellBounds.allPositionsWithin)
		{
			var sprite = ground.GetSprite(pos);
			if (sprite == null) continue;

			int mask = MaskFromName(sprite.name);
			if (mask == 0) continue;

			_masks[pos] = mask;
			_cells.Add(pos);
		}
	}

	void Update()
	{
		if (Time.time >= _nextSpawn && _pulses.Count < maxPulses)
		{
			_nextSpawn = Time.time + spawnInterval;
			Spawn();
		}

		float step = speed * CellLength() * Time.deltaTime;
		float fadeStep = Time.deltaTime / 0.15f;

		for (int i = _pulses.Count - 1; i >= 0; i--)
		{
			var p = _pulses[i];

			if (p.fading)
			{
				p.fade -= fadeStep;
				var c = p.sr.color;
				c.a = Mathf.Max(0f, p.fade);
				p.sr.color = c;

				if (p.fade <= 0f)
				{
					Destroy(p.go);
					_pulses.RemoveAt(i);
				}
				continue;
			}

			p.pos = Vector3.MoveTowards(p.pos, p.to, step);
			p.go.transform.position = p.pos;

			if ((p.pos - p.to).sqrMagnitude > 0.0001f) continue;

			// приехали в следующую клетку
			p.cell = p.toCell;
			p.stepsLeft--;

			if (p.stepsLeft <= 0 || !TryNext(p))
			{
				p.fading = true;
				p.fade = 1f;
			}
		}
	}

	void Spawn()
	{
		if (_cells.Count == 0) return;

		for (int attempt = 0; attempt < 12; attempt++)
		{
			var cell = _cells[Random.Range(0, _cells.Count)];
			int mask = _masks[cell];
			var bits = BitsOf(mask);
			if (bits.Count == 0) continue;

			int bit = bits[Random.Range(0, bits.Count)];
			var next = cell + DirOf(bit);
			if (!CanMove(next, Opposite(bit))) continue;

			CreatePulse(cell, next, bit);
			return;
		}
	}

	void CreatePulse(Vector3Int cell, Vector3Int next, int moveBit)
	{
		var go = new GameObject("Pulse");
		go.transform.SetParent(transform, false);

		var sr = go.AddComponent<SpriteRenderer>();
		sr.sprite = _glowSprite;
		sr.color = color;
		sr.sortingLayerName = sortingLayer;
		sr.sortingOrder = sortingOrder;

		var p = new Pulse
		{
			go = go,
			sr = sr,
			cell = cell,
			toCell = next,
			moveBit = moveBit,
			stepsLeft = Random.Range(minSteps, maxSteps + 1),
			pos = CellCenter(cell),
			to = CellCenter(next)
		};

		go.transform.position = p.pos;
		_pulses.Add(p);
	}

	bool TryNext(Pulse p)
	{
		if (!_masks.TryGetValue(p.cell, out int mask)) return false;

		int back = Opposite(p.moveBit);
		int options = mask & ~back;
		if (options == 0) return false;

		var bits = BitsOf(options);
		if (bits.Count == 0) return false;

		int bit = bits[Random.Range(0, bits.Count)];
		var next = p.cell + DirOf(bit);
		if (!CanMove(next, Opposite(bit))) return false;

		p.moveBit = bit;
		p.toCell = next;
		p.to = CellCenter(next);
		return true;
	}

	bool CanMove(Vector3Int cell, int requiredBit)
	{
		return _masks.TryGetValue(cell, out int mask) && (mask & requiredBit) != 0;
	}

	Vector3 CellCenter(Vector3Int cell) => ground.GetCellCenterWorld(cell);

	float CellLength()
	{
		if (ground == null || ground.layoutGrid == null) return 1f;
		var size = ground.layoutGrid.cellSize;
		return (Mathf.Abs(size.x) + Mathf.Abs(size.y)) * 0.5f;
	}

	static List<int> BitsOf(int mask)
	{
		var result = new List<int>(4);
		if ((mask & L) != 0) result.Add(L);
		if ((mask & R) != 0) result.Add(R);
		if ((mask & T) != 0) result.Add(T);
		if ((mask & B) != 0) result.Add(B);
		return result;
	}

	static int Opposite(int bit)
	{
		if (bit == L) return R;
		if (bit == R) return L;
		if (bit == T) return B;
		return T;
	}

	static Vector3Int DirOf(int bit)
	{
		if (bit == L) return new Vector3Int(-1, 0, 0);
		if (bit == R) return new Vector3Int(1, 0, 0);
		if (bit == T) return new Vector3Int(0, 1, 0);
		return new Vector3Int(0, -1, 0);
	}

	/// <summary>Маска соединений по имени спрайта, который сейчас рисует тайлмап.</summary>
	static int MaskFromName(string name)
	{
		if (string.IsNullOrEmpty(name)) return 0;

		if (name.Contains("path-ground")) return 0;
		if (name.Contains("path-cross")) return L | R | T | B;

		if (name.Contains("path-triple-left")) return L | T | B;
		if (name.Contains("path-triple-right")) return R | T | B;
		if (name.Contains("path-triple-top")) return L | R | T;
		if (name.Contains("path-triple-bottom")) return L | R | B;

		if (name.Contains("path-top-left-corner")) return L | T;
		if (name.Contains("path-top-right-corner")) return R | T;
		if (name.Contains("path-bottom-left-corner")) return L | B;
		if (name.Contains("path-bottom-right-corner")) return R | B;

		if (name.Contains("path-left-end")) return L;
		if (name.Contains("path-right-end")) return R;
		if (name.Contains("path-top-end")) return T;
		if (name.Contains("path-bottom-end")) return B;

		if (name.Contains("path-horizontal")) return L | R;
		if (name.Contains("path-vertical")) return T | B;

		return 0;
	}

	static Sprite MakeGlowSprite()
	{
		var tex = new Texture2D(4, 4, TextureFormat.RGBA32, false)
		{
			filterMode = FilterMode.Point,
			wrapMode = TextureWrapMode.Clamp
		};

		for (int y = 0; y < 4; y++)
		{
			for (int x = 0; x < 4; x++)
			{
				bool corner = (x == 0 || x == 3) && (y == 0 || y == 3);
				bool core = (x == 1 || x == 2) && (y == 1 || y == 2);
				byte a = corner ? (byte)0 : core ? (byte)255 : (byte)140;
				tex.SetPixel(x, y, new Color32(255, 255, 255, a));
			}
		}

		tex.Apply(false, true);
		return Sprite.Create(tex, new Rect(0, 0, 4, 4), new Vector2(0.5f, 0.5f), 16f);
	}
}
