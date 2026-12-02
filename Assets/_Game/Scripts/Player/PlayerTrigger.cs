using System;
using UnityEngine;

namespace Assets.Game.Scripts.PlayerNamespace
{
	public class PlayerTrigger : MonoBehaviour
	{
		public LayerMask ObstaclesLayer;

		public event Action OnObstacleHit;

		private void OnTriggerEnter2D(Collider2D collision)
		{
			if (CompareLayers(ObstaclesLayer, collision.gameObject.layer))
			{
				OnObstacleHit?.Invoke();
			}
		}

		bool CompareLayers(LayerMask targetLayer, int layer)
		{
			return (targetLayer.value & (1 << layer)) > 0;
		}
	}
}
