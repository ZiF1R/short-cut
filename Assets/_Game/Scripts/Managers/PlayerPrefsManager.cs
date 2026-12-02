using System;
using System.Diagnostics;
using UnityEngine;
using static UnityEngine.Rendering.DebugUI;

public static class PlayerPrefsManager
{
	public static event Action OnProgressChanged;

	public static string GetLevelKey(int sectionId, int levelId)
	{
		return string.Format("Level_{0}_{1}", sectionId, levelId);
	}

	public static bool IsLevelComplete(int sectionId, int levelId)
	{
		return PlayerPrefs.GetInt(
			GetLevelKey(sectionId, levelId)
		) == 1;
	}

	public static void SetLevelComplete(int sectionId, int levelId, int value = 1)
	{
		string levelKey = GetLevelKey(sectionId, levelId);
		PlayerPrefs.SetInt(levelKey, value);
		PlayerPrefs.Save();

		OnProgressChanged?.Invoke();
	}

	public static int GetSectionCompletedCount(int sectionId, int sectionLength)
	{
		int result = 0;

		for (int level = 0; level < sectionLength; level++)
		{
			string levelKey = GetLevelKey(sectionId, level + 1); // level number begins from 1
			result += PlayerPrefs.GetInt(levelKey) != 0 ? 1 : 0;
		}

		return result;
	}

	public static bool IsSectionUnlocked(int sectionId, int requiredCount, int previousSectionLength)
	{
		if (sectionId == 1) return true;
		else if (sectionId < 1) return false;

		return GetSectionCompletedCount(sectionId - 1, previousSectionLength) >= requiredCount;
	}

	[Conditional("UNITY_EDITOR")]
	public static void ResetPrefs(SectionData[] sections)
	{
		for (int i = 0; i < sections.Length; i++)
		{
			foreach (var level in sections[i].levels)
			{
				string levelKey = GetLevelKey(sections[i].id, level.id);
				PlayerPrefs.DeleteKey(levelKey);
			}
		}

		PlayerPrefs.Save();
		OnProgressChanged?.Invoke();
	}

	[Conditional("UNITY_EDITOR")]
	public static void SetAllComplete(SectionData[] sections)
	{
		for (int i = 0; i < sections.Length; i++)
		{
			foreach (var level in sections[i].levels)
			{
				string levelKey = GetLevelKey(sections[i].id, level.id);
				PlayerPrefs.SetInt(levelKey, 1);
			}
		}

		PlayerPrefs.Save();
		OnProgressChanged?.Invoke();
	}
}
