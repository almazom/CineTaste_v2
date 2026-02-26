"""
CineTaste Message Templates
Flexible, composable message formatting for Telegram
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import List, Optional, Dict, Callable
from enum import Enum
import json


class PriorityBadge(Enum):
    """Priority indicators"""
    MUST_SEE = "← MUST SEE"
    RECOMMENDED = "← рекомендуется"
    INTERESTING = ""


@dataclass
class MovieDisplay:
    """Prepared movie data for display"""
    index: int
    symbol: str
    title: str
    score: float
    director: str
    when_human: str  # "послезавтра (суббота, 28 февраля)"
    when_absolute: date
    times: List[str]
    badge: str = ""
    is_premium: bool = False


@dataclass  
class DayGroup:
    """Movies grouped by day"""
    date: date
    label: str  # "ПОСЛЕЗАВТРА (28.02)"
    movies: List[Dict] = field(default_factory=list)


class SymbolSet:
    """Number and marker symbols"""
    NUMBERS = ['①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧', '⑨', '⑩', 
               '⑪', '⑫', '⑬', '⑭', '⑮', '⑯', '⑰', '⑱', '⑲', '⑳']
    BULLET = '●'
    ARROW = '↳'
    STAR = '★'


class DateFormatter:
    """Human-readable date formatting in Russian"""
    
    MONTHS = {
        1: 'января', 2: 'февраля', 3: 'марта', 4: 'апреля',
        5: 'мая', 6: 'июня', 7: 'июля', 8: 'августа',
        9: 'сентября', 10: 'октября', 11: 'ноября', 12: 'декабря'
    }
    
    MONTHS_SHORT = {
        1: '01', 2: '02', 3: '03', 4: '04', 5: '05', 6: '06',
        7: '07', 8: '08', 9: '09', 10: '10', 11: '11', 12: '12'
    }
    
    WEEKDAYS = ['понедельник', 'вторник', 'среда', 'четверг', 
                'пятница', 'суббота', 'воскресенье']
    
    @classmethod
    def format_full(cls, d: date, reference: date = None) -> str:
        """Format: 'послезавтра (суббота, 28 февраля)'"""
        reference = reference or date.today()
        delta = (d - reference).days
        
        weekday = cls.WEEKDAYS[d.weekday()]
        month_name = cls.MONTHS[d.month]
        
        if delta == 0:
            relative = "сегодня"
        elif delta == 1:
            relative = "завтра"
        elif delta == 2:
            relative = "послезавтра"
        elif delta < 7:
            relative = f"через {delta} {cls._day_form(delta)}"
        elif delta < 14:
            relative = "через неделю"
        elif delta < 30:
            weeks = delta // 7
            relative = f"через {weeks} {cls._week_form(weeks)}"
        elif delta < 60:
            relative = "через месяц"
        else:
            relative = f"{d.strftime('%d %B')}"
        
        return f"{relative} ({weekday}, {d.day} {month_name})"
    
    @classmethod
    def format_short(cls, d: date, reference: date = None) -> str:
        """Format: 'ПОСЛЕЗАВТРА (28.02)'"""
        reference = reference or date.today()
        delta = (d - reference).days
        
        month_short = cls.MONTHS_SHORT[d.month]
        
        if delta == 0:
            label = "СЕГОДНЯ"
        elif delta == 1:
            label = "ЗАВТРА"
        elif delta == 2:
            label = "ПОСЛЕЗАВТРА"
        elif delta < 7:
            weekday = cls.WEEKDAYS[d.weekday()].upper()
            label = f"{weekday}"
        else:
            weekday = cls.WEEKDAYS[d.weekday()].upper()
            label = f"{weekday}"
        
        return f"{label} ({d.day:02d}.{month_short})"
    
    @classmethod
    def format_header_date(cls, d: date) -> str:
        """Format: '26 Февраля 2026'"""
        month_name = cls.MONTHS[d.month].capitalize()
        return f"{d.day} {month_name} {d.year}"
    
    @staticmethod
    def _day_form(n: int) -> str:
        if n % 10 == 1 and n % 100 != 11:
            return "день"
        elif n % 10 in [2, 3, 4] and n % 100 not in [12, 13, 14]:
            return "дня"
        else:
            return "дней"
    
    @staticmethod
    def _week_form(n: int) -> str:
        if n % 10 == 1 and n % 100 != 11:
            return "неделю"
        elif n % 10 in [2, 3, 4] and n % 100 not in [12, 13, 14]:
            return "недели"
        else:
            return "недель"


class MessageTemplate:
    """Base class for message templates"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.symbols = SymbolSet()
        self.date_fmt = DateFormatter()
    
    def render(self, movies: List[Dict], **kwargs) -> str:
        """Render message from movie data"""
        raise NotImplementedError
    
    def _prepare_movies(self, movies: List[Dict], reference_date: date = None) -> List[MovieDisplay]:
        """Convert raw movie data to display format"""
        reference = reference_date or date.today()
        displays = []
        
        # Sort by date
        sorted_movies = sorted(movies, 
                              key=lambda m: m.get('first_screening_date', date.max))
        
        for i, movie in enumerate(sorted_movies, 1):
            d = movie.get('first_screening_date')
            if not d:
                continue
            
            # Determine badge
            score = movie.get('taste_score', 0)
            if score >= 9:
                badge = PriorityBadge.MUST_SEE.value
            elif score >= 7:
                badge = PriorityBadge.RECOMMENDED.value
            else:
                badge = PriorityBadge.INTERESTING.value
            
            display = MovieDisplay(
                index=i,
                symbol=self.symbols.NUMBERS[i-1] if i <= len(self.symbols.NUMBERS) else f"{i}.",
                title=movie.get('title', 'Unknown'),
                score=score,
                director=movie.get('directors', ['N/A'])[0] if movie.get('directors') else 'N/A',
                when_human=self.date_fmt.format_full(d, reference),
                when_absolute=d,
                times=[s.get('time', '??:??') for s in movie.get('showtimes', [])][:3],
                badge=badge,
                is_premium=score >= 8
            )
            displays.append(display)
        
        return displays
    
    def _group_by_day(self, displays: List[MovieDisplay]) -> List[DayGroup]:
        """Group movies by day for calendar section"""
        from collections import defaultdict
        
        by_day = defaultdict(list)
        for d in displays:
            by_day[d.when_absolute].append({
                'title': d.title,
                'director': d.director,
                'is_premium': d.is_premium
            })
        
        groups = []
        for d in sorted(by_day.keys()):
            groups.append(DayGroup(
                date=d,
                label=self.date_fmt.format_short(d),
                movies=by_day[d]
            ))
        
        return groups


class StandardTemplate(MessageTemplate):
    """
    Standard template matching user's preferred format:
    
    CineTaste ● Синемапарк
    
    Сегодня 26 Февраля 2026
    
    ① Movie ● score/10
       Director: ...
       When: ...
       Time: ...
    
    ---
    
    КАЛЕНДАРЬ:
    
    DAY (DD.MM):
      ● Movie ← MUST SEE
    
    ---
    
    Footer message
    """
    
    def __init__(self, cinema_name: str = "Синемапарк", config: Dict = None):
        super().__init__(config)
        self.cinema_name = cinema_name
    
    def render(self, movies: List[Dict], reference_date: date = None, 
               footer_msg: str = None) -> str:
        """Render standard message"""
        reference = reference_date or date.today()
        displays = self._prepare_movies(movies, reference)
        day_groups = self._group_by_day(displays)
        
        if not displays:
            return self._render_empty(reference)
        
        lines = []
        
        # Header
        lines.append(f"CineTaste ● {self.cinema_name}")
        lines.append("")
        lines.append(f"Сегодня {self.date_fmt.format_header_date(reference)}")
        lines.append("")
        
        # Movie list
        for d in displays:
            lines.append(self._render_movie(d))
        
        # Calendar section
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("КАЛЕНДАРЬ:")
        lines.append("")
        
        for group in day_groups:
            lines.append(self._render_day_group(group))
        
        # Footer
        lines.append("")
        lines.append("---")
        lines.append("")
        
        if footer_msg:
            lines.append(footer_msg)
        else:
            lines.append(self._generate_footer(displays, reference))
        
        return "\n".join(lines)
    
    def _render_movie(self, d: MovieDisplay) -> str:
        """Render single movie entry"""
        lines = [
            f"{d.symbol} {d.title} ● {d.score:.1f}/10",
            f"   Режиссер: {d.director}",
            f"   Когда: {d.when_human}",
        ]
        
        if d.times:
            lines.append(f"   Время: {', '.join(d.times)}")
        
        lines.append("")  # Empty line between movies
        
        return "\n".join(lines)
    
    def _render_day_group(self, group: DayGroup) -> str:
        """Render calendar day group"""
        lines = [f"{group.label}:"]
        
        for movie in group.movies:
            badge = " ← MUST SEE" if movie['is_premium'] else ""
            director_short = f" ({movie['director'].split()[-1]})" if movie.get('director') else ""
            lines.append(f"  ● {movie['title']}{director_short}{badge}")
        
        lines.append("")
        return "\n".join(lines)
    
    def _render_empty(self, reference: date) -> str:
        """Render message when no movies found"""
        return f"""CineTaste ● {self.cinema_name}

Сегодня {self.date_fmt.format_header_date(reference)}

Нет фильмов, соответствующих вашим предпочтениям.

Попробуйте расширить вкусовой профиль в taste/taste.yaml
"""
    
    def _generate_footer(self, displays: List[MovieDisplay], reference: date) -> str:
        """Generate contextual footer message"""
        today_has = any(d.when_absolute == reference for d in displays)
        tomorrow = reference + timedelta(days=1)
        tomorrow_has = any(d.when_absolute == tomorrow for d in displays)
        
        if not today_has and not tomorrow_has:
            return "Сегодня и завтра — нет ваших фильмов"
        elif not today_has:
            return "Сегодня нет ваших фильмов, но завтра есть!"
        elif not tomorrow_has:
            return "Завтра нет ваших фильмов"
        else:
            return ""


class CompactTemplate(MessageTemplate):
    """Compact version for busy days"""
    
    def render(self, movies: List[Dict], reference_date: date = None) -> str:
        reference = reference_date or date.today()
        displays = self._prepare_movies(movies, reference)
        
        lines = [
            f"CineTaste ● {len(displays)} фильмов",
            "",
            f"Сегодня {self.date_fmt.format_header_date(reference)}",
            "",
        ]
        
        for d in displays:
            times_str = f" — {', '.join(d.times)}" if d.times else ""
            lines.append(f"{d.symbol} {d.title}{times_str}")
        
        return "\n".join(lines)


class DetailedTemplate(MessageTemplate):
    """Detailed version with descriptions"""
    
    def render(self, movies: List[Dict], reference_date: date = None) -> str:
        reference = reference_date or date.today()
        displays = self._prepare_movies(movies, reference)
        
        lines = [
            f"CineTaste ● Подробные рекомендации",
            "",
            f"Сегодня {self.date_fmt.format_header_date(reference)}",
            "",
        ]
        
        for d in displays:
            lines.append(f"{d.symbol} {d.title}")
            lines.append(f"   ★ Рейтинг: {d.score:.1f}/10")
            lines.append(f"   🎬 Режиссер: {d.director}")
            lines.append(f"   📅 Когда: {d.when_human}")
            lines.append(f"   🕐 Время: {', '.join(d.times) if d.times else 'уточняется'}")
            lines.append("")
        
        return "\n".join(lines)


class TemplateEngine:
    """Factory and registry for templates"""
    
    TEMPLATES = {
        'standard': StandardTemplate,
        'compact': CompactTemplate,
        'detailed': DetailedTemplate,
    }
    
    @classmethod
    def get(cls, name: str, **kwargs) -> MessageTemplate:
        """Get template by name"""
        template_class = cls.TEMPLATES.get(name, StandardTemplate)
        return template_class(**kwargs)
    
    @classmethod
    def list_templates(cls) -> List[str]:
        """List available template names"""
        return list(cls.TEMPLATES.keys())
    
    @classmethod
    def render(cls, template_name: str, movies: List[Dict], **kwargs) -> str:
        """Quick render with template name"""
        template = cls.get(template_name)
        return template.render(movies, **kwargs)


# Convenience function
def format_message(movies: List[Dict], template: str = 'standard', 
                   cinema_name: str = "Синемапарк", 
                   reference_date: date = None) -> str:
    """
    Format movie list into Telegram message.
    
    Args:
        movies: List of movie dicts with title, directors, taste_score, etc.
        template: 'standard', 'compact', or 'detailed'
        cinema_name: Name to show in header
        reference_date: Reference date for relative dates (default: today)
    
    Returns:
        Formatted message string
    """
    return TemplateEngine.render(
        template, 
        movies, 
        reference_date=reference_date
    )


# Test/example
if __name__ == '__main__':
    # Test data matching the user's example
    test_movies = [
        {
            'title': 'Апокалипсис сегодня',
            'directors': ['Франсис Форд Коппола'],
            'taste_score': 10.0,
            'first_screening_date': date(2026, 2, 28),
            'showtimes': [{'time': '18:00'}]
        },
        {
            'title': 'Приключение',
            'directors': ['Микеланджело Антониони'],
            'taste_score': 7.2,
            'first_screening_date': date(2026, 3, 2),
            'showtimes': [{'time': '19:30'}]
        },
        {
            'title': 'Андрей Рублев',
            'directors': ['Андрей Тарковский'],
            'taste_score': 9.5,
            'first_screening_date': date(2026, 3, 21),
            'showtimes': []
        },
        {
            'title': 'Убийство священного оленя',
            'directors': ['Йоргос Лантимос'],
            'taste_score': 8.5,
            'first_screening_date': date(2026, 3, 22),
            'showtimes': []
        },
    ]
    
    print("=" * 70)
    print("STANDARD TEMPLATE")
    print("=" * 70)
    print()
    
    template = StandardTemplate(cinema_name="Синемапарк")
    message = template.render(test_movies, reference_date=date(2026, 2, 26))
    print(message)
    
    print("\n" + "=" * 70)
    print("COMPACT TEMPLATE")
    print("=" * 70)
    print()
    
    compact = CompactTemplate()
    print(compact.render(test_movies, reference_date=date(2026, 2, 26)))
    
    print("\n" + "=" * 70)
    print("TEMPLATE ENGINE (quick render)")
    print("=" * 70)
    print()
    
    # Quick render
    quick = TemplateEngine.render('standard', test_movies, reference_date=date(2026, 2, 26))
    print(quick[:500] + "...")
