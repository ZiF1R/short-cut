using UnityEngine;

public class PCBGlowPulse : MonoBehaviour
{
	public SpriteRenderer target;
	public float minAlpha = 0.35f;
	public float maxAlpha = 1.0f;
	public float speed = 1.5f;
	[HideInInspector] public float phaseOffset;

	private Color baseColor;

	void Start()
	{
		if (target == null) target = GetComponentInChildren<SpriteRenderer>();
		if (target != null) baseColor = target.color;
	}

	void Update()
	{
		if (target == null) return;
		float s = Mathf.Sin(Time.time * speed + phaseOffset);
		float a = Mathf.Lerp(minAlpha, maxAlpha, (s + 1f) * 0.5f);
		var c = baseColor;
		c.a *= a;
		target.color = c;
	}
}
