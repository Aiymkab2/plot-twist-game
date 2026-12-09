# Делает рисунок Норы для Дня 3: та самая тёмная коморка (art/house/closet.png) на листе тетради.
# Запуск из папки проекта:
#   Godot_..._console.exe --headless --path . --script res://tools/closet_drawing.gd
extends SceneTree

const W := 512
const H := 384

func _init():
	var paper := Image.create(W, H, false, Image.FORMAT_RGBA8)
	paper.fill(Color(0, 0, 0, 0))
	paper.fill_rect(Rect2i(2, 6, W - 8, H - 10), Color("fbf6ea"))
	for y in range(30, H - 6, 22):                       # линейки
		paper.fill_rect(Rect2i(2, y, W - 8, 2), Color("cfe0f0"))
	paper.fill_rect(Rect2i(26, 6, 2, H - 10), Color("f2c3c3"))  # поля
	paper.fill_rect(Rect2i(W - 6, 10, 3, H - 12), Color("e6dcc6"))  # тень
	paper.fill_rect(Rect2i(6, H - 4, W - 10, 3), Color("e6dcc6"))
	paper.fill_rect(Rect2i(210, 0, 92, 18), Color(0.95, 0.9, 0.62, 0.85))  # скотч

	# сама коморка: картинка из игры, чуть светлее, чтобы читалась на бумаге
	var room := Image.load_from_file(ProjectSettings.globalize_path("res://art/house/closet.png"))
	room.convert(Image.FORMAT_RGBA8)
	room.resize(440, 246, Image.INTERPOLATE_LANCZOS)
	for y in room.get_height():
		for x in room.get_width():
			var c := room.get_pixel(x, y)
			# светлее и немного «карандашно»: смешиваем с цветом бумаги и добавляем зерно
			var k := 1.7 + randf_range(-0.12, 0.12)
			c = Color(min(c.r * k, 1.0), min(c.g * k, 1.0), min(c.b * k, 1.0))
			c = c.lerp(Color("fbf6ea"), 0.12)
			# неровный край, как будто рисовали от руки
			var edge = min(min(x, room.get_width() - 1 - x), min(y, room.get_height() - 1 - y))
			c.a = clamp((edge + randf_range(-3, 3)) / 6.0, 0.0, 1.0)
			room.set_pixel(x, y, c)
	paper.blend_rect(room, Rect2i(0, 0, 440, 246), Vector2i(40, 62))

	# загнутый уголок
	for i in 26:
		for j in 26 - i:
			paper.set_pixel(W - 6 - j, 6 + i, Color(0, 0, 0, 0) if j < 24 - i else Color("e6dcc6"))

	var out := ProjectSettings.globalize_path("res://art/draw/room_paper.png")
	print("save ", out, " ", paper.save_png(out))
	quit()
