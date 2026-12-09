// Баллы клиента в Stress Relief. Менять их можно только через Add().
public class Score
{
	private int _points = 0;

	public int Points => _points;

	public void Add(int amount)
	{
		if (amount > 0) _points += amount;
	}

	// Хватает ли баллов, чтобы открыть предмет
	public bool CanAfford(int cost) => _points >= cost;
}
