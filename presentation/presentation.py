from pptx import Presentation
from pptx.util import Inches
from pptx.enum.shapes import MSO_SHAPE

# Create presentation
prs = Presentation()

# Helper function to add slide with picture placeholder
def add_slide_with_placeholder(prs, layout_index, title_text, content_text, placeholder_idx=1):
    slide = prs.slides.add_slide(prs.slide_layouts[layout_index])
    title = slide.shapes.title
    title.text = title_text
    content = slide.placeholders[placeholder_idx]
    content.text = content_text
    # Add a rectangular shape as a visual placeholder for an image
    slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(4), Inches(2), Inches(3), Inches(2))
    return slide

# Slide 1: Introduction
add_slide_with_placeholder(prs, 0, "Ядерная энергетика", "Цель: Рассмотреть основы, преимущества и проблемы")

# Slide 2: Binding Energy
add_slide_with_placeholder(prs, 1, "Энергия связи", "Энергия связи: энергия для расщепления ядра\nФормула: ΔE = Δm * c^2\nПример: для дейтерия ΔE ≈ 3,59 * 10^-13 Дж")

# Slide 3: Uranium Fission
add_slide_with_placeholder(prs, 1, "Деление ядер урана", "Деление урана-235: ядро + нейтрон → 2 осколка + 2-3 нейтрона\nЦепная реакция: нейтроны вызывают новые деления\nУсловия: критическая масса (~50 кг), замедлитель, оболочка")

# Slide 4: Nuclear Reactor
add_slide_with_placeholder(prs, 1, "Ядерный реактор", "Устройство: активная зона, уран-235, замедлитель (вода), стержни\nПреобразование энергии: ядерная → тепловая → электрическая\nПример: 1 г урана = 2,5 т нефти")

# Slide 5: Advantages of Nuclear Power Plants
add_slide_with_placeholder(prs, 1, "Преимущества АЭС", "Малый расход топлива\nЭкологическая чистота: меньше радионуклидов, нет кислотных дождей\nСравнение: АЭС vs ТЭС")

# Slide 6: Challenges of Nuclear Power Plants
add_slide_with_placeholder(prs, 1, "Проблемы АЭС", "Ядерное оружие, отходы, аварии (Чернобыль, Фукусима)\nРешения: контроль МАГАТЭ, переработка отходов, безопасность")

# Slide 7: Thermonuclear Energy
add_slide_with_placeholder(prs, 1, "Термоядерная энергетика", "Реакция: H-2 + H-3 → He-4 + n-1\nПреимущество: больше энергии на нуклон\nПроблема: удержание плазмы (магнитные поля)\nПример: Солнце (водородный цикл)")

# Slide 8: Conclusion
add_slide_with_placeholder(prs, 1, "Заключение", "Ядерная энергетика: эффективна, но требует безопасности\nБудущее: развитие термоядерных технологий")

# Save presentation
prs.save("nuclear_energy_presentation.pptx")