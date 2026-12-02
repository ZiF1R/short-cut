using System.Collections;
using UnityEngine;

public class SetAllCompleteButton : MonoBehaviour
{
	public LevelsDatabase database;

	public void SetAllComplete()
	{
		if (database == null)
		{
			Debug.LogError("ResetProgressButton: не назначен LevelsDatabase");
			return;
		}

		PlayerPrefsManager.SetAllComplete(database.sections);
		Debug.Log("Прогресс обновлен");
	}
}
