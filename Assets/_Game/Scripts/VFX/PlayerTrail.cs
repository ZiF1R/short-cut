using UnityEngine;

[RequireComponent(typeof(TrailRenderer))]
[RequireComponent(typeof(SpriteRenderer))]
public class PlayerTrail : MonoBehaviour
{
	[Header("Форма")]
	public float lifetime = 0.08f;
	public float width = 0.4f;

	[Header("Цвет")]
	public Color headColor = new Color(0.75f, 0.99f, 1f, 0.9f);
	public Color tailColor = new Color(0.15f, 0.55f, 0.75f, 0f);

	[Header("Сортировка")]
	public string sortingLayer = "Entities";
	public int sortingOrder = 0;

	private TrailRenderer _trail;

	void Awake()
	{
		_trail = GetComponent<TrailRenderer>();

		_trail.time = lifetime;
		_trail.minVertexDistance = 0.02f;
		_trail.widthMultiplier = 1f;
		_trail.widthCurve = new AnimationCurve(
			new Keyframe(0f, width),
			new Keyframe(1f, 0f));
		_trail.numCapVertices = 2;
		_trail.numCornerVertices = 2;
		_trail.alignment = LineAlignment.View;
		_trail.textureMode = LineTextureMode.Stretch;
		_trail.generateLightingData = false;
		_trail.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
		_trail.receiveShadows = false;

		var gradient = new Gradient();
		gradient.SetKeys(
			new[]
			{
				new GradientColorKey(headColor, 0f),
				new GradientColorKey(tailColor, 1f)
			},
			new[]
			{
				new GradientAlphaKey(headColor.a, 0f),
				new GradientAlphaKey(0f, 1f)
			});
		_trail.colorGradient = gradient;

		_trail.sortingLayerName = sortingLayer;
		_trail.sortingOrder = sortingOrder;
		_trail.emitting = true;
		_trail.Clear();
	}

	public void Clear()
	{
		if (_trail != null) _trail.Clear();
	}

	public void SetEmitting(bool value)
	{
		if (_trail != null) _trail.emitting = value;
	}
}
