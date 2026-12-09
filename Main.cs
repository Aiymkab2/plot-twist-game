using Godot;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Threading.Tasks;

public partial class Main : Control
{
	// Все шаги сценария по их id
	private readonly Dictionary<string, Step> _steps = new();

	// Состояние игры
	private readonly Score _score = new();
	private string _lang = "ru";   // язык игры: "ru" или "en", выбирается в меню перед игрой
	private string _currentBg = "";

	// Узлы сцены
	private TextureRect _background;
	private ColorRect _girl;
	private TextureRect _nora;   // спрайт Норы (необязательный)
	private TextureRect _room;   // комната Норы в центральном квадрате (необязательная)
	private bool _drawingShown = false;
	private Label _dialogue;
	private VBoxContainer _choices;
	private TextureRect _drawing;
	private Label _hud;
	private ColorRect _black;
	private Label _card;
	private AudioStreamPlayer _sfx;
	private AudioStreamPlayer _music;   // фоновая музыка: днём мелодия, ночью ветер
	private AudioStreamPlayer _voice;   // «голос» Норы: короткие пиксельные звуки
	private AudioStreamPlayer _cry;     // вскрик после удара
	private string _musicName = "";
	private Weapon _weapon;              // предмет, выбранный последним (null = удара нет)
	private int _talkId = 0;             // номер текущей реплики, чтобы старая печать текста остановилась

	// Эффекты (День 4 и День 5)
	private Control _frame;              // центральный квадрат GameFrame
	private CanvasItem _textPanel;
	private ColorRect _glitch;           // цветная полоса сбоя поверх квадрата
	private Texture2D _noraTex;          // обычный спрайт Норы, к которому возвращаемся после сбоя
	private bool _flicker = false;       // День 5: Нора мерцает
	private AudioStreamPlayer _glitchSfx; // тихие звуки сбоев
	private readonly ColorRect[] _midGlitch = new ColorRect[2]; // небольшие полосы сбоя посередине экрана
	private Vector2 _noraPos;
	private int _glitchId = 0;

	// Все предметы ночи по их id (knife, glove, saw, gun). Каждый сам считает свои раны.
	private readonly Dictionary<string, Weapon> _arsenal =
		new Weapon[] { new Knife(), new Glove(), new Saw(), new Gun() }.ToDictionary(w => w.Id);

	// Эффекты экрана по значению Step.Fx
	private readonly Dictionary<string, IScreenEffect> _effects = new()
	{
		["glitch"] = new GlitchEffect(),
		["flicker"] = new FlickerEffect(),
		["grow"] = new GrowEffect(),
		["crt"] = new CrtOffEffect(),
	};

	public override void _Ready()
	{
		_background = GetNode<TextureRect>("Background");
		_girl = GetNode<ColorRect>("GameFrame/Girl");
		_dialogue = GetNode<Label>("GameFrame/DialogueLabel");
		_choices = GetNode<VBoxContainer>("GameFrame/Choices");
		_drawing = GetNodeOrNull<TextureRect>("GameFrame/Drawing");   // необязательный
		_hud = GetNode<Label>("HUD");
		_black = GetNode<ColorRect>("BlackOverlay");
		_card = GetNode<Label>("BlackOverlay/CardLabel");
		_sfx = GetNode<AudioStreamPlayer>("Sfx");
		_nora = GetNodeOrNull<TextureRect>("GameFrame/NoraSprite");
		_room = GetNodeOrNull<TextureRect>("GameFrame/Room");
		_frame = GetNode<Control>("GameFrame");
		_textPanel = GetNodeOrNull<CanvasItem>("GameFrame/TextPanel");

		_glitch = new ColorRect { Visible = false, MouseFilter = MouseFilterEnum.Ignore };
		_frame.AddChild(_glitch);   // последним, чтобы быть поверх всего в квадрате
		for (int i = 0; i < _midGlitch.Length; i++)
		{
			_midGlitch[i] = new ColorRect { Visible = false, MouseFilter = MouseFilterEnum.Ignore };
			_frame.AddChild(_midGlitch[i]);
		}
		if (_nora != null) _noraPos = _nora.Position;

		_music = new AudioStreamPlayer { VolumeDb = -10 };
		_voice = new AudioStreamPlayer { VolumeDb = -14 };
		_cry = new AudioStreamPlayer { VolumeDb = -9 };
		_glitchSfx = new AudioStreamPlayer { VolumeDb = -17 };
		AddChild(_glitchSfx);
		AddChild(_music);
		AddChild(_voice);
		AddChild(_cry);
		LoadRoom();

		ShowLanguageMenu();
	}

	// Перед игрой: выбор языка. Русский берёт data/scenario.json, английский data/scenario_en.json
	private void ShowLanguageMenu()
	{
		SetBackground("room_0");
		_girl.Visible = false;
		if (_nora != null) _nora.Visible = false;
		_dialogue.Text = "Выберите язык\nChoose your language";
		_dialogue.VisibleCharacters = -1;
		UpdateMusic();

		foreach (var (label, lang) in new[] { ("Русский", "ru"), ("English", "en") })
		{
			var btn = new Button { Text = label, CustomMinimumSize = new Vector2(0, 36) };
			btn.Pressed += () => StartGame(lang);
			_choices.AddChild(btn);
		}
	}

	private void StartGame(string lang)
	{
		_lang = lang;
		LoadScenario();
		Go("d1_greet");
	}

	// Короткие надписи интерфейса на выбранном языке
	private string T(string ru, string en) => _lang == "en" ? en : ru;

	// Читает сценарий выбранного языка и раскладывает шаги по id
	private void LoadScenario()
	{
		string file = _lang == "en" ? "res://data/scenario_en.json" : "res://data/scenario.json";
		string json = FileAccess.GetFileAsString(file);
		json = json.TrimStart('\uFEFF'); // убираем невидимую метку кодировки, если она есть

		var options = new JsonSerializerOptions { PropertyNameCaseInsensitive = true };
		var list = JsonSerializer.Deserialize<List<Step>>(json, options);

		foreach (var step in list)
			_steps[step.Id] = step;
	}

	// Переход к шагу по id: сердце игры
	private async void Go(string id)
	{
		if (!_steps.TryGetValue(id, out var step))
		{
			GD.PushError($"Шаг не найден: {id}");
			return;
		}

		ClearChoices();
		_talkId++; // останавливаем печать прошлой реплики
		_score.Add(step.ScoreAdd);

		if (!string.IsNullOrEmpty(step.Bg))
		{
			_currentBg = step.Bg;
			ClearWounds(); // новый день или новая ночь: раны «откатываются»
			SetBackground(step.Bg);
		}

		_hud.Visible = _currentBg == "closet";
		_hud.Text = $"Stress Relief   |   {T("Баллы", "Points")}: {_score.Points}   |   {T("Сессия оплачена", "Session paid")}";

		// Удар: звук выбранного предмета, потом вскрик. Иначе обычный звук шага.
		if (step.Black > 0 && _weapon != null)
		{
			PlayHit(_weapon);
			AddWound(_weapon); // рана появится, когда экран снова станет светлым
			_weapon = null;
		}
		else
		{
			PlaySfx(step.Sfx);
		}

		// Заставка ("НОЧЬ 1"): чёрный экран с текстом, потом сама идёт дальше
		if (step.Card != null)
		{
			_music.Stop();      // на заставке тишина
			_musicName = "";
			ShowBlack(step.Card);
			if (string.IsNullOrEmpty(step.Next)) return; // последняя заставка остаётся на экране
			await Wait(step.Black);
			HideBlack();
			Go(step.Next);
			return;
		}

		// Чёрный экран перед репликой (например, звук удара)
		if (step.Black > 0)
		{
			ShowBlack("");
			await Wait(step.Black);
			HideBlack();
		}

		ShowStep(step);
	}

	// Показывает реплику и кнопки
	private async void ShowStep(Step step)
	{
		SetExpression(step.Expr);
		SetDrawing(step.Img);

		UpdateMusic();

		// Эффекты из сценария
		if (step.Fx != null && _effects.TryGetValue(step.Fx, out var effect))
		{
			await effect.Play(this);
			if (effect.EndsGame) return;
		}

		// Кто говорит (Step.Who): Нора, система или искажённый голос финала
		var speaker = Speaker.For(step.Who);
		_dialogue.Text = step.Text ?? "";
		_dialogue.AddThemeColorOverride("font_color", speaker.TextColor);
		Talk(_dialogue.Text, speaker.VoiceFor(step));

		if (step.Choices != null && step.Choices.Count > 0)
		{
			foreach (var c in step.Choices)
			{
				string label = c.Cost > 0 ? $"{c.Text} ({c.Cost})" : c.Text;
				AddButton(label, c.Next, !_score.CanAfford(c.Cost), c.Sfx);
			}
			return;
		}

		if (string.IsNullOrEmpty(step.Next)) return;

		if (step.Auto > 0)
		{
			await Wait(step.Auto);
			Go(step.Next);
		}
		else
		{
			AddButton(T("Далее ▶", "Next ▶"), step.Next, false);
		}
	}

	private void AddButton(string text, string next, bool disabled, string weapon = null)
	{
		var btn = new Button
		{
			Text = text,
			Disabled = disabled,
			CustomMinimumSize = new Vector2(0, 36)
		};
		btn.Pressed += () =>
		{
			if (weapon != null && _arsenal.TryGetValue(weapon, out var w)) _weapon = w;
			Go(next);
		};
		_choices.AddChild(btn);
	}

	private void ClearChoices()
	{
		foreach (Node child in _choices.GetChildren())
		{
			_choices.RemoveChild(child);
			child.QueueFree();
		}
	}

	private void SetBackground(string bg)
	{
		string path = $"res://art/house/{bg}.png";
		_background.Texture = ResourceLoader.Exists(path) ? GD.Load<Texture2D>(path) : null;
	}

	// Пока нет спрайтов: выражение Норы = цвет заглушки
	private void SetExpression(string expr)
	{
		if (string.IsNullOrEmpty(expr)) return;

		_girl.Color = expr switch
		{
			"smile" => new Color(1f, 0.85f, 0.4f),
			"scared" => new Color(0.9f, 0.3f, 0.3f),
			"blank" => new Color(0.5f, 0.5f, 0.55f),
			_ => new Color(0.9f, 0.9f, 0.9f)
		};

		if (_nora != null)
		{
			var tex = NoraTex(expr);
			if (tex != null)
			{
				_nora.Texture = tex;
				_noraTex = tex;
				// слои ран нарисованы под позу blank/sad, на других спрайтах их прячем
				bool fits = expr == "blank" || expr == "sad";
				foreach (Node child in _nora.GetChildren())
					if (child is CanvasItem ci) ci.Visible = fits;
			}
		}

		UpdateNora();
	}

	// Комната Норы: одна картинка на всю игру, не меняется между днём и ночью
	private void LoadRoom()
	{
		const string path = "res://art/room/nora_room.png";
		if (_room != null && ResourceLoader.Exists(path))
			_room.Texture = GD.Load<Texture2D>(path);
	}

	private Texture2D NoraTex(string expr)
	{
		string path = $"res://art/nora/{expr}.png";
		return ResourceLoader.Exists(path) ? GD.Load<Texture2D>(path) : null;
	}

	// Показывает спрайт Норы, а если его нет, цветную заглушку. Рисунок на бумаге Нору не прячет.
	private void UpdateNora()
	{
		bool hasSprite = _nora != null && _nora.Texture != null;
		_girl.Visible = !hasSprite;
		if (_nora != null) _nora.Visible = hasSprite;
	}

	private void SetDrawing(string img)
	{
		string path = $"res://art/draw/{img}.png";
		bool show = _drawing != null && !string.IsNullOrEmpty(img) && ResourceLoader.Exists(path);

		if (_drawing != null)
		{
			if (show) _drawing.Texture = GD.Load<Texture2D>(path);
			_drawing.Visible = show;
		}
		_drawingShown = show;
		UpdateNora();
	}

	// Ищет звук в папке audio (ogg, wav или mp3). Если файла нет, возвращает null.
	private AudioStream LoadAudio(string name)
	{
		if (string.IsNullOrEmpty(name)) return null;
		foreach (var ext in new[] { "ogg", "wav", "mp3" })
		{
			string path = $"res://audio/{name}.{ext}";
			if (ResourceLoader.Exists(path))
				return GD.Load<AudioStream>(path);
		}
		return null;
	}

	private void PlayOn(AudioStreamPlayer player, string name)
	{
		var stream = LoadAudio(name);
		if (stream == null) return;
		player.Stream = stream;
		player.Play();
	}

	// Звуки сбоев (glitch, freeze) играют тихо и сопровождаются лёгким сбоем посередине экрана
	private void PlaySfx(string name)
	{
		if (name == "glitch" || name == "freeze")
		{
			PlayOn(_glitchSfx, name);
			ScreenGlitch(name == "freeze" ? 1.9f : 0.35f);
			return;
		}
		PlayOn(_sfx, name);
	}

	// Звук предмета, а чуть позже вскрик Норы. Паузу задаёт сам предмет (у пилы дольше).
	private async void PlayHit(Weapon weapon)
	{
		PlayOn(_sfx, weapon.HitSound);
		await Wait(weapon.CryDelay);
		PlayOn(_cry, weapon.CrySound);
	}

	// Фон: днём милая мелодия, ночью (в коморке) тихий ветер. Играет по кругу.
	private void UpdateMusic()
	{
		if (_frame.Scale != Vector2.One) return; // финал: музыки нет
		string want = _currentBg == "closet" ? "night_wind" : "day_music";
		if (want == _musicName) return;
		_musicName = want;
		_music.VolumeDb = want == "night_wind" ? -12 : -21;  // тихо, чтобы не мешать

		var stream = LoadAudio(want);
		if (stream is AudioStreamWav wav)
		{
			wav.LoopMode = AudioStreamWav.LoopModeEnum.Forward;
			wav.LoopBegin = 0;
			wav.LoopEnd = (int)(wav.GetLength() * wav.MixRate);
		}
		else if (stream is AudioStreamOggVorbis ogg)
		{
			ogg.Loop = true;
		}
		_music.Stream = stream;
		if (stream != null) _music.Play();
	}

	// Текст появляется по буквам, и на каждую вторую букву звучит «голос», как в пиксельных играх
	private async void Talk(string text, string voiceName)
	{
		int id = _talkId;
		var blip = LoadAudio(voiceName);
		_dialogue.VisibleCharacters = 0;

		for (int i = 1; i <= text.Length; i++)
		{
			if (id != _talkId) return; // уже началась другая реплика
			_dialogue.VisibleCharacters = i;
			if (blip != null && i % 2 == 1 && char.IsLetterOrDigit(text[i - 1]))
			{
				_voice.Stream = blip;
				_voice.PitchScale = (float)GD.RandRange(0.92, 1.12);
				_voice.Play();
			}
			await Wait(0.035f);
		}
		if (id == _talkId) _dialogue.VisibleCharacters = -1;
	}

	// ---------- Эффекты ----------

	// Цветная полоса сбоя в случайном месте квадрата
	private void GlitchBand()
	{
		float h = (float)GD.RandRange(20, 140);
		_glitch.Position = new Vector2(0, (float)GD.RandRange(0, 720 - h));
		_glitch.Size = new Vector2(720, h);
		_glitch.Color = GD.Randf() < 0.5f ? new Color(1f, 0f, 0.6f, 0.4f) : new Color(0f, 1f, 0.9f, 0.4f);
		_glitch.Visible = true;
	}

	// Лёгкий сбой посередине экрана: тонкие цветные полоски и чуть дёргается Нора
	private async void ScreenGlitch(float seconds)
	{
		int id = ++_glitchId;
		ulong end = Time.GetTicksMsec() + (ulong)(seconds * 1000);
		while (Time.GetTicksMsec() < end && id == _glitchId)
		{
			foreach (var r in _midGlitch)
			{
				r.Visible = GD.Randf() < 0.6f;
				float w = (float)GD.RandRange(80, 360);
				r.Size = new Vector2(w, (float)GD.RandRange(3, 14));
				r.Position = new Vector2(360 - w / 2 + (float)GD.RandRange(-50, 50), (float)GD.RandRange(290, 430));
				r.Color = GD.Randf() < 0.5f ? new Color(1f, 0f, 0.6f, 0.35f) : new Color(0f, 1f, 0.9f, 0.35f);
			}
			if (_nora != null && _nora.Scale == Vector2.One)
				_nora.Position = _noraPos + new Vector2(GD.Randf() < 0.5f ? (float)GD.RandRange(-4, 4) : 0, 0);
			await Wait(0.05f);
		}
		if (id != _glitchId) return;
		foreach (var r in _midGlitch) r.Visible = false;
		if (_nora != null) _nora.Position = _noraPos;
	}

	// ---------- Раны ----------

	// Добавляет следующий слой раны этого предмета (knife_1, knife_2 ...). Слои ложатся по порядку ударов.
	private void AddWound(Weapon weapon)
	{
		if (_nora == null) return;
		string path = weapon.NextWoundPath();
		if (path == null) return; // все раны этого предмета уже показаны

		var layer = new TextureRect
		{
			Texture = GD.Load<Texture2D>(path),
			ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
			StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
			MouseFilter = MouseFilterEnum.Ignore
		};
		_nora.AddChild(layer);
		layer.SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect);
	}

	private void ClearWounds()
	{
		foreach (var weapon in _arsenal.Values)
			weapon.ResetWounds();
		if (_nora == null) return;
		foreach (Node child in _nora.GetChildren())
			child.QueueFree();
	}

	// День 4: на 1–2 кадра видна пострадавшая Нора, потом всё как было
	public async Task Glitch()
	{
		var hurt = NoraTex("scared2");
		if (_nora == null || hurt == null) return;
		PlaySfx("glitch");
		_nora.Texture = hurt;
		GlitchBand();
		await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
		await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
		_nora.Texture = _noraTex;
		_glitch.Visible = false;
	}

	// День 5: Нора мерцает между обычной и пострадавшей, всё быстрее
	public async void Flicker()
	{
		var hurt = NoraTex("scared2");
		if (_nora == null || hurt == null || _flicker) return;
		_flicker = true;
		float interval = 1.3f;
		while (_flicker)
		{
			await Wait(interval);
			if (!_flicker) return;
			_nora.Texture = hurt;
			GlitchBand();
			PlayOn(_glitchSfx, "glitch");
			ScreenGlitch(0.05f + interval * 0.05f);
			await Wait(0.05f + interval * 0.05f);
			if (!_flicker) return;
			_nora.Texture = _noraTex;
			_glitch.Visible = false;
			interval = Mathf.Max(0.12f, interval * 0.88f);
		}
	}

	// Финал: мерцание кончается, Нора разрастается на весь квадрат
	public void Grow()
	{
		_flicker = false;
		_glitch.Visible = false;
		_music.Stop();
		if (_textPanel != null) _textPanel.Visible = false;

		_dialogue.AddThemeFontSizeOverride("font_size", 34);
		_dialogue.AddThemeColorOverride("font_outline_color", Colors.Black);
		_dialogue.AddThemeConstantOverride("outline_size", 10);
		_dialogue.HorizontalAlignment = HorizontalAlignment.Center;

		if (_nora == null) return;
		_nora.PivotOffset = new Vector2(_nora.Size.X / 2, _nora.Size.Y * 0.22f); // примерно лицо
		var tw = CreateTween();
		tw.TweenProperty(_nora, "scale", new Vector2(2.6f, 2.6f), 3.0)
		  .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
	}

	// Конец: картинка схлопывается в точку, как старый телевизор, звук обрывается, игра закрывается
	public async void CrtOff()
	{
		_flicker = false;
		_music.Stop();
		_voice.Stop();
		_cry.Stop();
		_dialogue.Visible = false;
		_background.Visible = false;
		_hud.Visible = false;

		_frame.PivotOffset = _frame.Size / 2;
		_sfx.Stop();        // крик обрывается вместе с картинкой
		_glitchSfx.Stop();
		PlayOn(_sfx, "crt_off"); // щелчок выключения телевизора
		var tw = CreateTween();
		tw.TweenProperty(_frame, "scale", new Vector2(1f, 0.004f), 0.12);
		tw.Parallel().TweenProperty(_frame, "modulate", new Color(3f, 3f, 3f), 0.12);
		tw.TweenProperty(_frame, "scale", new Vector2(0f, 0.004f), 0.15);
		await ToSignal(tw, Tween.SignalName.Finished);
		_frame.Visible = false;
		await Wait(1.5f);
		GetTree().Quit();
	}

	private void ShowBlack(string cardText)
	{
		_card.Text = cardText ?? "";
		_black.Visible = true;
	}

	private void HideBlack()
	{
		_black.Visible = false;
	}

	private async Task Wait(float seconds)
	{
		await ToSignal(GetTree().CreateTimer(seconds), SceneTreeTimer.SignalName.Timeout);
	}
}
