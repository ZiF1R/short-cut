using UnityEngine;

public class ResetProgressButton : MonoBehaviour
{
	public LevelsDatabase database;

    public void ResetProgress()
	{
		if (database == null)
		{
			Debug.LogError("ResetProgressButton: не назначен LevelsDatabase");
			return;
		}

		PlayerPrefsManager.ResetPrefs(database.sections);
		Debug.Log("Прогресс сброшен");
	}
}
