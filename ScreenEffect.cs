using System.Threading.Tasks;

// Эффект экрана из поля Step.Fx. Каждый эффект знает только, что запустить в игре.
public interface IScreenEffect
{
	Task Play(Main game);
	bool EndsGame => false;   // true: после эффекта реплика и кнопки уже не показываются
}

// День 4: 1–2 кадра пострадавшей Норы
public class GlitchEffect : IScreenEffect
{
	public Task Play(Main game) => game.Glitch();
}

// День 5: Нора мерцает, всё быстрее
public class FlickerEffect : IScreenEffect
{
	public Task Play(Main game) { game.Flicker(); return Task.CompletedTask; }
}

// Финал: Нора разрастается на весь квадрат
public class GrowEffect : IScreenEffect
{
	public Task Play(Main game) { game.Grow(); return Task.CompletedTask; }
}

// Конец: экран схлопывается в точку, игра закрывается
public class CrtOffEffect : IScreenEffect
{
	public bool EndsGame => true;
	public Task Play(Main game) { game.CrtOff(); return Task.CompletedTask; }
}
