using System;
using UnityEngine;
using UnityEngine.Audio;
using UnityEngine.SceneManagement;

/// <summary>
/// Персистентный аудио-менеджер: фоновая музыка (меню/уровни) и SFX.
/// Единственный владелец музыки — источников с нашими треками вне этого
/// компонента быть не должно (защита от задвоения после перехода в меню).
/// </summary>
public class AudioManager : MonoBehaviour
{
	[Header("Audio Mixer")]
	public AudioMixer mainMixer;

	[Header("Music")]
	public AudioSource musicSource;
	public AudioClip menuTheme;
	public AudioClip levelTheme;

	[Header("SFX")]
	public AudioSource sfxSource;
	public AudioClip uiClick;
	public AudioClip uiSlider;
	public AudioClip moveSlide;
	public AudioClip wallHit;
	public AudioClip deathZap;
	public AudioClip finishLevel;
	public AudioClip winJingle;

	public enum Sfx
	{
		UiClick,
		UiSlider,
		MoveSlide,
		WallHit,
		Death,
		Finish,
		Win,
	}

	private static readonly float[] SfxVolume =
	{
		0.8f, // UiClick
		0.55f, // UiSlider
		0.75f, // MoveSlide
		0.45f, // WallHit
		1f, // Death
		0.9f, // Finish
		1f, // Win
	};

	private AudioClip _currentMusic;
	private AudioClip _pendingMusic;
	private bool _audioUnlocked;
	private float _lastSliderTick;

	void Awake()
	{
		CleanupStrayMusic();
	}

	void Start()
	{
		float musicVol = PlayerPrefs.GetFloat("MusicVolume", 0.5f);
		float sfxVol = PlayerPrefs.GetFloat("SFXVolume", 0.5f);

		SetMusicVolume(musicVol);
		SetSfxVolume(sfxVol);
	}

	void OnEnable() => SceneManager.sceneLoaded += OnSceneLoaded;
	void OnDisable() => SceneManager.sceneLoaded -= OnSceneLoaded;

	void OnSceneLoaded(Scene scene, LoadSceneMode mode)
	{
		bool isLevel = scene.name.StartsWith("Level_", StringComparison.Ordinal);
		_pendingMusic = isLevel ? levelTheme : menuTheme;

		// в уровнях титульного экрана нет — звук доступен сразу
		if (isLevel) UnlockAudio();

		if (_audioUnlocked) PlayMusic(_pendingMusic);
	}

	/// <summary>
	/// Разрешить старт музыки. Нужно первое взаимодействие игрока
	/// (WebGL не даёт запускать аудио до жеста) — титульный экран
	/// вызывает это при закрытии.
	/// </summary>
	public void UnlockAudio()
	{
		if (_audioUnlocked) return;

		_audioUnlocked = true;
		if (_pendingMusic != null) PlayMusic(_pendingMusic);
	}

	/// <summary>
	/// Убираем посторонние источники наших треков: сцена могла оставить
	/// свой BackgroundMusic — тогда после возврата в меню музыка играла бы
	/// дважды. Удаляем только компоненты-источники, объекты не трогаем.
	/// </summary>
	void CleanupStrayMusic()
	{
		foreach (AudioSource source in FindObjectsByType<AudioSource>(FindObjectsInactive.Include))
		{
			if (source == null || source == musicSource || source == sfxSource) continue;
			if (IsOurMusic(source.clip) || (source.name == "BackgroundMusic" && source.loop))
				Destroy(source);
		}
	}

	bool IsOurMusic(AudioClip clip) => clip != null && (clip == menuTheme || clip == levelTheme);

	/// <summary>
	/// Переключить фоновый трек. Повторный вызов с тем же треком ничего не делает.
	/// </summary>
	public void PlayMusic(AudioClip clip)
	{
		if (musicSource == null || _currentMusic == clip) return;

		_currentMusic = clip;
		musicSource.pitch = 1f;
		musicSource.Stop();
		musicSource.clip = clip;

		if (clip != null) musicSource.Play();
	}

	public void PlaySfx(Sfx id)
	{
		var (clip, pitchMin, pitchMax) = id switch
		{
			Sfx.UiClick => (uiClick, 1f, 1f),
			Sfx.UiSlider => (uiSlider, 1f, 1f),
			Sfx.MoveSlide => (moveSlide, 0.96f, 1.06f), // лёгкая вариация против монотонности
			Sfx.WallHit => (wallHit, 0.9f, 1.1f),
			Sfx.Death => (deathZap, 1f, 1f),
			Sfx.Finish => (finishLevel, 1f, 1f),
			Sfx.Win => (winJingle, 1f, 1f),
			_ => (null, 1f, 1f),
		};

		PlayClip(clip, SfxVolume[(int)id], pitchMin, pitchMax);
	}

	public void PlayClip(AudioClip clip, float volume, float pitchMin, float pitchMax)
	{
		if (clip == null || sfxSource == null) return;

		float pitch = Math.Abs(pitchMax - pitchMin) < 0.001f
			? pitchMin
			: UnityEngine.Random.Range(pitchMin, pitchMax);

		sfxSource.pitch = pitch;
		sfxSource.PlayOneShot(clip, volume);
	}

	/// <summary>
	/// Тик для слайдеров громкости — с коротким кулдауном, иначе тикает каждый кадр.
	/// </summary>
	public void SliderTick()
	{
		if (Time.unscaledTime - _lastSliderTick < 0.09f) return;

		_lastSliderTick = Time.unscaledTime;
		PlaySfx(Sfx.UiSlider);
	}

	public void SetMusicVolume(float value)
	{
		SetVolume(value, "MusicVolume");
	}

	public void SetSfxVolume(float value)
	{
		SetVolume(value, "SFXVolume");
	}

	void SetVolume(float value, string key)
	{
		float db = Mathf.Log10(Mathf.Max(value, 0.0001f)) * 20f;
		mainMixer.SetFloat(key, db);
		PlayerPrefs.SetFloat(key, value);
		PlayerPrefs.Save();
	}
}
