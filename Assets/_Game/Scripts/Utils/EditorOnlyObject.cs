using UnityEngine;

public class EditorOnlyObject : MonoBehaviour
{
	void Awake()
	{
		if (!Application.isEditor)
		{
			Destroy(gameObject);
		}
	}
}
