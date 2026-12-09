using Godot;

// Предмет, который ночью выбирает клиент. Общий базовый класс для всех предметов.
// Каждый предмет сам помнит, сколько ран он уже оставил (поле закрыто снаружи).
public abstract class Weapon
{
    private int _wounds = 0;   // сколько ран этого предмета уже видно на Норе

    public abstract string Id { get; }            // knife, glove, saw, gun: совпадает с Choice.Sfx
    public virtual float CryDelay => 0.35f;        // пауза между звуком удара и вскриком

    public string HitSound => Id;                  // audio/knife.wav
    public string CrySound => Id + "_cry";         // audio/knife_cry.wav

    // Путь к следующей ране (knife_1, knife_2 ...) или null, если все раны уже показаны
    public string NextWoundPath()
    {
        string path = $"res://art/nora/wounds/{Id}_{_wounds + 1}.png";
        if (!ResourceLoader.Exists(path)) return null;
        _wounds++;
        return path;
    }

    // Новый день или новая ночь: раны «откатываются»
    public void ResetWounds() => _wounds = 0;
}

public class Knife : Weapon
{
    public override string Id => "knife";
}

public class Glove : Weapon
{
    public override string Id => "glove";
}

public class Saw : Weapon
{
    public override string Id => "saw";
    public override float CryDelay => 0.5f;   // пила «заводится» дольше, вскрик позже
}

public class Gun : Weapon
{
    public override string Id => "gun";
}
