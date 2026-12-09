using System.Collections.Generic;

// Один вариант ответа (кнопка) в шаге сценария.
public class Choice
{
	public string Text { get; set; }   // текст на кнопке
	public string Next { get; set; }   // id шага, куда ведёт кнопка
	public int Cost { get; set; }      // сколько баллов нужно, чтобы кнопка была активна (0 = всегда)
	public string Sfx { get; set; }    // звук предмета (knife, glove, saw, gun); после него играет вскрик <sfx>_cry
}

// Один шаг сценария. Всё необязательное, кроме Id.
public class Step
{
	public string Id { get; set; }         // уникальное имя шага
	public string Bg { get; set; }         // фон: room_0, room_1 ... или closet (если пусто, остаётся прежний)
	public string Expr { get; set; }       // выражение Норы: smile, scared, blank (если пусто, остаётся прежнее)
	public string Who { get; set; }        // "system" = красный текст, иначе говорит Нора
	public string Text { get; set; }       // реплика
	public string Next { get; set; }       // куда идти дальше (если нет кнопок выбора)
	public string Sfx { get; set; }        // имя звука из папки audio (без расширения)
	public string Img { get; set; }        // имя рисунка из папки art/draw (без расширения)
	public string Card { get; set; }       // текст заставки на чёрном экране, например "НОЧЬ 1"
	public float Black { get; set; }       // сколько секунд держать чёрный экран
	public float Auto { get; set; }        // если больше 0: перейти дальше само через столько секунд
	public int ScoreAdd { get; set; }      // сколько баллов прибавить при входе в шаг
	public string Fx { get; set; }         // эффект: glitch, flicker, grow, crt
	public List<Choice> Choices { get; set; }  // кнопки выбора
}
