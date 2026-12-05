#Button Templates

import pygame

#NOTE: STUFFS INSIDE ARE TEMPLATES THAT ARE REUSABLE.
# Button, Dropdown, Slider, Etc.
class Button:
    def __init__ (self, text, text_color, rect, color,  hover_color, border_radius = 0):

        self.text = text
        self.text_color = text_color
        self.rect = rect
        self.x, self.y = rect.x, rect.y
        self.width, self.height = rect.size
        self.color = color
        self.hover_color = hover_color
        self.border_radius = border_radius

        self.font = pygame.font.Font(None, 30)



    def draw(self, surface):

        mouse_pos = pygame.mouse.get_pos()

        current_color = ( self.hover_color if self.rect.collidepoint(mouse_pos) else self.color)

        pygame.draw.rect(surface, current_color, self.rect, border_radius=self.border_radius) #draws bg


        text_surface = self.font.render(self.text, True, self.text_color)

        text_rect = text_surface.get_rect(center = self.rect.center)
        surface.blit(text_surface, text_rect)

    def is_clicked(self,event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                return self.rect.collidepoint(event.pos)

        return False



class DropdownMenu:
    def __init__(
            self, 
            options, 
            rect, 
            font = None, 
            bg_color = (35,55,65),
            hover_color = (55,85,95), 
            text_color = (255,255,255), 
            border_color = (115,226, 208)
    ):

        self.options = options
        self.rect = rect
        self.font = font or pygame.font.Font(None, 26)

        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.border_color = border_color

        self.is_open = False
        self.selected_option = None
        self.row_height = 34
        self.option_rects = []

    def get_option_rects(self):
        self.option_rects = []

        for index in range( len( self.options)):
            option_rect = pygame.Rect(
                self.rect.x,
                self.rect.bottom + index * self.row_height,
                self.rect.width,
                self.row_height
            )
            self.option_rects.append(option_rect)
        return self.option_rects

    def draw(self, surface):
        mouse_pos = pygame.mouse.get_pos()

        #Dropdown button:

        current_color = (
            self.hover_color
            if self.rect.collidepoint(mouse_pos)
            else self.bg_color
        )
        pygame.draw.rect(surface, current_color, self.rect)
        pygame.draw.rect(
            surface, self.border_color, self.rect, 2
        )

        label = self.selected_option or "Sort By"

        text_surface = self.font.render(
            label, True, self.text_color
        )
        surface.blit(
            text_surface,
            text_surface.get_rect(
                midleft = (self.rect.x + 10, self.rect.centery)
            )
        )

        #Dropdown Arrow

        arrow_x = self.rect.right - 16
        arrow_y = self.rect.centery

        pygame.draw.polygon(
            surface, 
            self.text_color,
            [
                (arrow_x - 5, arrow_y - 3),
                (arrow_x + 5, arrow_y -3),
                (arrow_x, arrow_y +4)

            ]
        )

        #OPTIONS:

        if self.is_open:
            for index, option_rect in enumerate( self.get_option_rects()):
                color = (
                    self.hover_color
                    if option_rect.collidepoint(mouse_pos)
                    else self.bg_color
                )

                pygame.draw.rect(
                    surface, color, option_rect
                )
                pygame.draw.rect(
                    surface, self.border_color, option_rect, 1
                )

                option_text = self.font.render(
                    str(self.options[index]),
                    True,
                    self.text_color
                )

                surface.blit(
                    option_text,
                    option_text.get_rect(
                        midleft = (
                            option_rect.x + 10,
                            option_rect.centery
                        )
                    )
                )
    def handle_event(self, event):
        if event.type != pygame.MOUSEBUTTONDOWN:
            return None

        if event.button != 1:
            return None

        if self.is_open:

            for index, option_rect in enumerate(self.get_option_rects()):
                if option_rect.collidepoint(event.pos):
                    self.selected_option = self.options[index]
                    self.close()
                    return self.selected_option

            if self.rect.collidepoint(event.pos):
                self.close()
                return None

        if self.rect.collidepoint(event.pos):
            self.is_open = True

        return None

    def get_selected(self):
        return self.selected_option

    def close(self):
        self.is_open = False

class ScrollList:
    def __init__(self, rect, row_height, row_gap = 8, scroll_speed = 40):
        self.rect = rect
        self.row_height = row_height
        self.row_gap = row_gap
        self.scroll_speed = scroll_speed
        self.scroll_offset = 0
        self.row_count = 0

    def set_row_count(self, row_count):
        self.row_count = row_count
        self.clamp_scroll()

    def get_content_height(self):
        if self.row_count == 0:
            return 0
        return self.row_count * (self.row_height + self.row_gap) - self.row_gap

    def get_max_scroll(self):
        return max(0, self.get_content_height() - self.rect.height)

    def clamp_scroll(self):
        self.scroll_offset = max(0, min (self.scroll_offset, self.get_max_scroll()))

    def handle_event(self, event):
        if (
            event.type == pygame.MOUSEWHEEL
            and self.rect.collidepoint(pygame.mouse.get_pos())
        ):
            self.scroll_offset -= event.y * self.scroll_speed
            self.clamp_scroll()
            return True
        return False

    def get_row_rect(self, index):
        return pygame.Rect(
            self.rect.x,
            self.rect.y + index * (self.row_height + self.row_gap) - self.scroll_offset,
            self.rect.width,
            self.row_height
        )

    def get_visible_rows(self):
        visible_rows = []
        for index in range(self.row_count):
            row_rect = self.get_row_rect(index)
            if row_rect.bottom < self.rect.top:
                continue
            if row_rect.top > self.rect.bottom:
                break
            visible_rows.append((index, row_rect))
        return visible_rows

    def get_row_at_pos(self, mouse_pos):
        if not self.rect.collidepoint(mouse_pos):
            return None
        for index, row_rect in self.get_visible_rows():
            if row_rect.collidepoint(mouse_pos):
                return index
        return None

    def start_clip (self, surface):
        surface.set_clip(self.rect)

    def end_clip(self, surface):
        surface.set_clip(None)

    def draw_scrollbar(
            self, surface,
            track_color = (35,55, 65),
            thumb_color = (155,226,208)
    ):
        max_scroll  = self.get_max_scroll()
        if max_scroll <= 0:
            return

        track_rect = pygame.Rect(
            self.rect.right + 6,
            self.rect.y,
            8,
            self.rect.height
        )

        pygame.draw.rect(surface, track_color, track_rect, border_radius = 4)

        thumb_height = max(
            30, 
            int(track_rect.height * self.rect.height / self.get_content_height())
        )

        thumb_y = track_rect.y + int(
            (track_rect.height - thumb_height) * self.scroll_offset / max_scroll
        )

        thumb_rect = pygame.Rect(
            track_rect.x,
            thumb_y,
            track_rect.width,
            thumb_height
        )

        pygame.draw.rect(surface, thumb_color, thumb_rect, border_radius = 4)