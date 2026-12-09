using Godot;

// Тот, кто произносит реплику. От него зависят цвет текста и «голос» букв.
public abstract class Speaker
{
    public abstract Color TextColor { get; }
    protected abstract string Voice { get; }

    // Какой звук играть на буквах этой реплики (null = без звука)
    public virtual string VoiceFor(Step step) => Voice;

    private static readonly Speaker NoraVoice = new Nora();
    private static readonly Speaker System = new SystemVoice();
    private static readonly Speaker Distorted = new DistortedVoice();

    // Поле Step.Who из сценария → нужный говорящий
    public static Speaker For(string who) => who switch
    {
        "system" => System,
        "distort" => Distorted,
        _ => NoraVoice
    };
}

// Обычная Нора: тёмно-розовый текст
public class Nora : Speaker
{
    public override Color TextColor => new Color(0.29f, 0.14f, 0.2f);
    protected override string Voice => "voice_nora";
}

// Голос системы Stress Relief: красный текст
public class SystemVoice : Speaker
{
    public override Color TextColor => new Color(0.75f, 0.05f, 0.12f);
    protected override string Voice => "voice_system";
}

// Искажённый голос финала
public class DistortedVoice : Speaker
{
    public override Color TextColor => new Color(0.75f, 0.05f, 0.12f);
    protected override string Voice => "voice_distort";

    // На финальном крике слышен только сам крик, без «голоса» букв
    public override string VoiceFor(Step step) =>
        string.IsNullOrEmpty(step.Sfx) ? Voice : null;
}
