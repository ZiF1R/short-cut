using System;
using UnityEngine;

public class FinishTrigger : MonoBehaviour
{
	public static event Action OnFinishReached;

	private const string PLAYER_TAG = "Player";

	private void OnTriggerEnter2D(Collider2D collision)
	{
		if (collision.CompareTag(PLAYER_TAG))
		{
			OnFinishReached?.Invoke();
		}
	}
}
