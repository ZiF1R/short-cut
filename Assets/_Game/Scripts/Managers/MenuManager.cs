using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

public class MenuManager : MonoBehaviour
{
	[Header("References")]
	public GameObject LevelPrefab;
	public GameObject LevelSeparator;

	[System.Serializable]
	public class SectionUI
	{
		public SectionData sectionData;

		public TextMeshProUGUI sectionHeaderText;
		public GameObject levelsPlacement;
		public GameObject lockOverlay;
		public Color color;
	}

	public SectionUI[] sections;

	private readonly List<GameObject> _spawned = new();

	void Start()
	{
		#if UNITY_EDITOR
		//PlayerPrefsManager.SetLevelComplete(0, 1);
		//PlayerPrefsManager.SetLevelComplete(0, 2);
		#endif

		UpdateUI();
		TitleScreen.Show();
	}

	void UpdateUI()
	{
		ClearSpawned();

		for (int i = 0; i < sections.Length; i++)
		{
			SectionUI section = sections[i];
			SectionData data = section.sectionData;

			if (data == null)
			{
				Debug.LogError($"В SectionUI #{i} не назначен SectionData!");
				continue;
			}

			section.sectionHeaderText.text = section.sectionData.sectionName;
			section.sectionHeaderText.color = section.color;

			bool isUnlocked = i == 0 ||
				PlayerPrefsManager.IsSectionUnlocked(
					data.id, data.requiredCompletedLevels, sections[i - 1].sectionData.levels.Length
				);

			section.lockOverlay.SetActive(!isUnlocked);

			for (int j = 0; j < section.sectionData.levels.Length; j++)
			{
				RectTransform levelPlacement = section.levelsPlacement.GetComponent<RectTransform>();

				RenderLevelButton(section.sectionData.levels[j].id, section, levelPlacement);

				if (j < section.sectionData.levels.Length - 1)
				{
					RenderLevelSeparator(section.color, levelPlacement);
				}
			}
		}
	}

	void RenderLevelButton(int levelId, SectionUI section, RectTransform placement)
	{
		GameObject button = Instantiate(LevelPrefab, placement);
		TextMeshProUGUI levelName = button.GetComponentInChildren<TextMeshProUGUI>();
		Outline btnOutline = button.GetComponent<Outline>();
		bool isCompleted = PlayerPrefsManager.IsLevelComplete(section.sectionData.id, levelId);

		btnOutline.effectColor = new Color(section.color.r, section.color.g, section.color.b, 0.5f);
		if (isCompleted)
		{
			button.GetComponent<Image>().color = new Color(section.color.r, section.color.g, section.color.b, 0.4f);
			levelName.text = "V";
			levelName.color = Color.white;
		}
		else
		{
			levelName.text = levelId.ToString();
			levelName.color = section.color;
		}

		Button btn = button.GetComponent<Button>();
		btn.onClick.RemoveAllListeners();
		btn.onClick.AddListener(() =>
		{
			ManagersRoot.Instance?.Audio?.PlaySfx(AudioManager.Sfx.UiClick);
			GameManager.LoadLevel(section.sectionData.id, levelId);
		});
		_spawned.Add(button);
	}

	void RenderLevelSeparator(Color color, RectTransform placement)
	{
		GameObject separator = Instantiate(LevelSeparator, placement);
		separator.GetComponent<Image>().color = color;
		_spawned.Add(separator);
	}

	void ClearSpawned()
	{
		foreach (var go in _spawned)
			if (go != null) Destroy(go);

		_spawned.Clear();
	}

	private void OnEnable()
	{
		PlayerPrefsManager.OnProgressChanged += UpdateUI;
	}

	private void OnDisable()
	{
		PlayerPrefsManager.OnProgressChanged -= UpdateUI;
	}

	void OnDestroy()
	{
		PlayerPrefsManager.OnProgressChanged -= UpdateUI;
		ClearSpawned();
	}
}
