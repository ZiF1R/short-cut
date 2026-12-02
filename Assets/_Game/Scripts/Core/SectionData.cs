using UnityEngine;

[CreateAssetMenu(fileName = "NewSection", menuName = "Game/Level Section")]
public class SectionData : ScriptableObject
{
	public int id;
	public string sectionName;
	public int requiredCompletedLevels;
	public LevelData[] levels;
}

[System.Serializable]
public class LevelData
{
	public int id;
	//public string sceneName;
	// добавить сложность, имя сцены и т.д.
}
