using UnityEngine;

[RequireComponent(typeof(SpriteRenderer))]
public class SpriteLoop : MonoBehaviour
{
	public Sprite[] frames;
	public float fps = 8f;
	public bool randomStart = true;

	private SpriteRenderer _sr;
	private float _time;
	private int _index = -1;

	void Awake()
	{
		_sr = GetComponent<SpriteRenderer>();

		if (frames == null || frames.Length == 0 || fps <= 0f)
		{
			enabled = false;
			return;
		}

		if (randomStart)
			_time = Random.value * (frames.Length / fps);
	}

	void Update()
	{
		_time += Time.deltaTime;

		int index = Mathf.FloorToInt(_time * fps) % frames.Length;

		if (index != _index)
		{
			_index = index;
			_sr.sprite = frames[index];
		}
	}
}
