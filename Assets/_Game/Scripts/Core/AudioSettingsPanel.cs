using UnityEngine;
using UnityEngine.UI;

public class AudioSettingsPanel : MonoBehaviour
{
	[Header("UI Sliders")]
	public Slider musicSlider;
	public Slider sfxSlider;

	private void OnEnable()
	{
		float musicVol = PlayerPrefs.GetFloat("MusicVolume", 0.5f);
		float sfxVol = PlayerPrefs.GetFloat("SFXVolume", 0.5f);

		musicSlider.value = musicVol;
		sfxSlider.value = sfxVol;

		musicSlider.onValueChanged.AddListener(ManagersRoot.Instance.Audio.SetMusicVolume);
		sfxSlider.onValueChanged.AddListener(ManagersRoot.Instance.Audio.SetSfxVolume);
		musicSlider.onValueChanged.AddListener(OnSliderMoved);
		sfxSlider.onValueChanged.AddListener(OnSliderMoved);
	}

	void OnSliderMoved(float _)
	{
		ManagersRoot.Instance.Audio.SliderTick();
	}

	void FlushListeners()
	{
		if (musicSlider != null)
		{
			musicSlider.onValueChanged.RemoveListener(ManagersRoot.Instance.Audio.SetMusicVolume);
			musicSlider.onValueChanged.RemoveListener(OnSliderMoved);
		}
		if (sfxSlider != null)
		{
			sfxSlider.onValueChanged.RemoveListener(ManagersRoot.Instance.Audio.SetSfxVolume);
			sfxSlider.onValueChanged.RemoveListener(OnSliderMoved);
		}
	}

	void OnDisable()
	{
		FlushListeners();
	}

	private void OnDestroy()
	{
		FlushListeners();
	}
}
