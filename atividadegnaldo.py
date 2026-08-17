import os
import random
import sys
import pygame

pygame.init()
pygame.mixer.init()

LARGURA_TELA = 900
ALTURA_TELA = 700
FPS = 60
tela = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
pygame.display.set_caption("Desviador de Meteoros - Edição Avançada")
relogio = pygame.time.Clock()

COR_FUNDO = (15, 10, 30)           
BRANCO = (255, 255, 255)
ROXO_NAVE = (180, 70, 255)         
AMARELO_LIME = (200, 255, 0)
CINZA_METEORO = (180, 100, 80)     
CINZA_ESCURO = (120, 60, 50)
VERMELHO_TEXTO = (255, 70, 70)
AMARELO_PONTOS = (255, 215, 0)
VERDE_POWERUP = (0, 255, 150)
AZUL_POWERUP = (80, 180, 255)

fonte_hud = pygame.font.SysFont("arial", 22, bold=True)
fonte_titulo = pygame.font.SysFont("arial", 46, bold=True)
fonte_subtitulo = pygame.font.SysFont("arial", 22)

ARQUIVO_HIGHSCORE = "highscore.txt"

def carregar_highscore():
    if os.path.exists(ARQUIVO_HIGHSCORE):
        try:
            with open(ARQUIVO_HIGHSCORE, "r") as f:
                return int(f.read().strip())
        except ValueError:
            return 0
    return 0

def salvar_highscore(score):
    try:
        with open(ARQUIVO_HIGHSCORE, "w") as f:
            f.write(str(score))
    except Exception as e:
        print(f"Erro ao salvar high score: {e}")

def criar_som_sintetizado(tipo):
    """Gera sons em tempo de execução para evitar dependência de arquivos .wav externados."""
    sample_rate = 22050
    pygame.mixer.set_num_channels(8)
    
    if tipo == "ponto":
        duration = 0.1
        n_samples = int(sample_rate * duration)
        buf = bytearray()
        for i in range(n_samples):
            v = 127 + int(60 * (1 if (i // 10) % 2 == 0 else -1))
            buf.append(v)
        return pygame.mixer.Sound(buffer=bytes(buf))
    elif tipo == "colisao":
        duration = 0.25
        n_samples = int(sample_rate * duration)
        buf = bytearray()
        for i in range(n_samples):
            v = random.randint(30, 225)
            buf.append(v)
        return pygame.mixer.Sound(buffer=bytes(buf))
    elif tipo == "powerup":
        duration = 0.15
        n_samples = int(sample_rate * duration)
        buf = bytearray()
        for i in range(n_samples):
            freq = 400 + (i * 400 // n_samples)
            v = 127 + int(50 * (1 if (i // (sample_rate // freq)) % 2 == 0 else -1))
            buf.append(v)
        return pygame.mixer.Sound(buffer=bytes(buf))

som_ponto = criar_som_sintetizado("ponto")
som_colisao = criar_som_sintetizado("colisao")
som_powerup = criar_som_sintetizado("powerup")

def criar_sprite_nave():
    surface = pygame.Surface((44, 54), pygame.SRCALPHA)
    # Desenho da Nave estilo Sprite
    pontos_corpo = [(22, 0), (0, 54), (44, 54)]
    pygame.draw.polygon(surface, ROXO_NAVE, pontos_corpo)
    pygame.draw.polygon(surface, AMARELO_LIME, [(22, 5), (6, 50), (38, 50)], 2)
    pygame.draw.circle(surface, BRANCO, (22, 22), 7)
    return surface
def criar_spritesheet_explosao():
    """Cria uma folha de sprites (Sprite Sheet) animada em memória para a explosão."""
    num_frames = 6
    largura_frame = 60
    altura_frame = 60
    sheet = pygame.Surface((largura_frame * num_frames, altura_frame), pygame.SRCALPHA)
    
    for i in range(num_frames):
        raio = 5 + i * 5
        cor = (255, 255 - i * 35, 0)
        centro = (i * largura_frame + largura_frame // 2, altura_frame // 2)
        pygame.draw.circle(sheet, cor, centro, raio)
        if raio > 6:
            pygame.draw.circle(sheet, (255, 50, 50), centro, raio // 2)
            
    frames = []
    for i in range(num_frames):
        rect = pygame.Rect(i * largura_frame, 0, largura_frame, altura_frame)
        frames.append(sheet.subsurface(rect))
    return frames

sprite_nave = criar_sprite_nave()
frames_explosao = criar_spritesheet_explosao()
class Explosao(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.frames = frames_explosao
        self.index = 0
        self.image = self.frames[self.index]
        self.rect = self.image.get_rect(center=(x, y))
        self.tempo_animacao = 0
    def update(self):
        self.tempo_animacao += 1
        if self.tempo_animacao % 4 == 0:
            self.index += 1
            if self.index < len(self.frames):
                self.image = self.frames[self.index]
            else:
                self.kill()
class Jogador:
    def __init__(self):
        self.largura = 44
        self.altura = 54
        self.x = LARGURA_TELA // 2 - self.largura // 2
        self.y = ALTURA_TELA - self.altura - 25
        self.velocidade = 9
        self.rect = pygame.Rect(self.x, self.y, self.largura, self.altura)
        self.image = sprite_nave

    def mover(self, teclas):
        if teclas[pygame.K_LEFT] or teclas[pygame.K_a]:
            self.x -= self.velocidade
        if teclas[pygame.K_RIGHT] or teclas[pygame.K_d]:
            self.x += self.velocidade

        # Clamping
        if self.x < 0:
            self.x = 0
        elif self.x > LARGURA_TELA - self.largura:
            self.x = LARGURA_TELA - self.largura

        self.rect.x = self.x
        self.rect.y = self.y

    def desenhar(self, superficie):
        superficie.blit(self.image, (self.x, self.y))
class Meteoro:
    def __init__(self, vel_min=3.0, vel_max=7.0):
        self.tamanho = random.randint(30, 60)
        self.x = random.randint(0, LARGURA_TELA - self.tamanho)
        self.y = random.randint(-120, -self.tamanho)
        self.velocidade = random.uniform(vel_min, vel_max)

    def mover(self):
        self.y += self.velocidade

    def saiu_da_tela(self):
        return self.y > ALTURA_TELA

    def get_hitbox(self):
        return pygame.Rect(self.x, self.y, self.tamanho, self.tamanho)

    def desenhar(self, superficie):
        rect = pygame.Rect(self.x, self.y, self.tamanho, self.tamanho)
        pygame.draw.rect(superficie, CINZA_METEORO, rect, border_radius=6)
        rect_int = pygame.Rect(self.x + 4, self.y + 4, self.tamanho - 8, self.tamanho - 8)
        pygame.draw.rect(superficie, CINZA_ESCURO, rect_int, border_radius=4)

class PowerUp:
    def __init__(self):
        self.tamanho = 24
        self.x = random.randint(20, LARGURA_TELA - 40)
        self.y = -40
        self.velocidade = 4
        self.tipo = random.choice(["PONTOS", "LENTO"])
        self.rect = pygame.Rect(self.x, self.y, self.tamanho, self.tamanho)

    def mover(self):
        self.y += self.velocidade
        self.rect.y = self.y

    def saiu_da_tela(self):
        return self.y > ALTURA_TELA

    def desenhar(self, superficie):
        cor = VERDE_POWERUP if self.tipo == "PONTOS" else AZUL_POWERUP
        pygame.draw.rect(superficie, cor, self.rect, border_radius=12)
        
        simbolo = "+" if self.tipo == "PONTOS" else "S"
        txt = fonte_hud.render(simbolo, True, (0, 0, 0))
        txt_rect = txt.get_rect(center=self.rect.center)
        superficie.blit(txt, txt_rect)

def gerar_estrelas(quantidade):
    return [(random.randint(0, LARGURA_TELA), random.randint(0, ALTURA_TELA), random.choice([1, 2, 3])) for _ in range(quantidade)]

def desenhar_fundo(superficie, estrelas):
    superficie.fill(COR_FUNDO)
    for ex, ey, tam in estrelas:
        pygame.draw.circle(superficie, BRANCO, (ex, ey), tam)

def desenhar_texto_centralizado(superficie, texto, fonte, cor, y_offset=0):
    text_surface = fonte.render(texto, True, cor)
    rect = text_surface.get_rect(center=(LARGURA_TELA // 2, ALTURA_TELA // 2 + y_offset))
    superficie.blit(text_surface, rect)

def main():
    estado_jogo = "MENU"
    dificuldade = "MEDIO" 
    
    high_score = carregar_highscore()
    estrelas = gerar_estrelas(100)
    grupo_explosoes = pygame.sprite.Group()

    jogador = None
    meteoros = []
    powerups = []
    pontuacao = 0
    vidas = 3              
    tempo_lento = 0        

    vel_min, vel_max, qtd_meteoros = 3.0, 7.0, 6

    rodando = True
    while rodando:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                rodando = False

            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    rodando = False

                if estado_jogo == "MENU":
                    if evento.key == pygame.K_1 or evento.key == pygame.K_KP1:
                        dificuldade = "FACIL"
                    elif evento.key == pygame.K_2 or evento.key == pygame.K_KP2:
                        dificuldade = "MEDIO"
                    elif evento.key == pygame.K_3 or evento.key == pygame.K_KP3:
                        dificuldade = "DIFICIL"

                    if evento.key == pygame.K_SPACE or evento.key == pygame.K_RETURN:
                        if dificuldade == "FACIL":
                            vel_min, vel_max, qtd_meteoros = 2.0, 5.0, 4
                        elif dificuldade == "MEDIO":
                            vel_min, vel_max, qtd_meteoros = 3.5, 7.5, 6
                        elif dificuldade == "DIFICIL":
                            vel_min, vel_max, qtd_meteoros = 5.0, 10.0, 9

                        jogador = Jogador()
                        meteoros = [Meteoro(vel_min, vel_max) for _ in range(qtd_meteoros)]
                        powerups = []
                        grupo_explosoes.empty()
                        pontuacao = 0
                        vidas = 3
                        tempo_lento = 0
                        estado_jogo = "JOGANDO"

                elif estado_jogo == "GAME_OVER":
                    if evento.key == pygame.K_r:
                        estado_jogo = "MENU"

        desenhar_fundo(tela, estrelas)

        if estado_jogo == "MENU":
            desenhar_texto_centralizado(tela, "DESVIADOR DE METEOROS", fonte_titulo, ROXO_NAVE, -140)
            desenhar_texto_centralizado(tela, f"RECORDE ATUAL: {high_score}", fonte_hud, AMARELO_PONTOS, -80)

            desenhar_texto_centralizado(tela, "Selecione a Dificuldade:", fonte_subtitulo, BRANCO, -20)
            
            c_f = AMARELO_LIME if dificuldade == "FACIL" else BRANCO
            c_m = AMARELO_LIME if dificuldade == "MEDIO" else BRANCO
            c_d = AMARELO_LIME if dificuldade == "DIFICIL" else BRANCO

            desenhar_texto_centralizado(tela, "1 - FÁCIL", fonte_hud, c_f, 20)
            desenhar_texto_centralizado(tela, "2 - MÉDIO", fonte_hud, c_m, 50)
            desenhar_texto_centralizado(tela, "3 - DIFÍCIL", fonte_hud, c_d, 80)

            desenhar_texto_centralizado(tela, "Pressione ESPAÇO para Começar", fonte_subtitulo, VERDE_POWERUP, 150)

        elif estado_jogo == "JOGANDO":
            teclas = pygame.key.get_pressed()
            jogador.mover(teclas)

            fator_vel = 1.0
            if tempo_lento > 0:
                tempo_lento -= 1
                fator_vel = 0.5
            for meteoro in meteoros[:]:
                meteoro.y += meteoro.velocidade * fator_vel

                if meteoro.get_hitbox().colliderect(jogador.rect):
                    som_colisao.play()
                    grupo_explosoes.add(Explosao(meteoro.x + meteoro.tamanho // 2, meteoro.y + meteoro.tamanho // 2))
                    meteoros.remove(meteoro)
                    meteoros.append(Meteoro(vel_min, vel_max))
                    
                    vidas -= 1
                    if vidas <= 0:
                        estado_jogo = "GAME_OVER"
                        if pontuacao > high_score:
                            high_score = pontuacao
                            salvar_highscore(high_score)
                elif meteoro.saiu_da_tela():
                    meteoros.remove(meteoro)
                    pontuacao += 1
                    som_ponto.play()
                    meteoros.append(Meteoro(vel_min, vel_max))

                    if random.random() < 0.10 and len(powerups) < 2:
                        powerups.append(PowerUp())

            for pu in powerups[:]:
                pu.mover()
                if pu.rect.colliderect(jogador.rect):
                    som_powerup.play()
                    if pu.tipo == "PONTOS":
                        pontuacao += 5
                    elif pu.tipo == "LENTO":
                        tempo_lento = 180 
                    powerups.remove(pu)
                elif pu.saiu_da_tela():
                    powerups.remove(pu)

            for meteoro in meteoros:
                meteoro.desenhar(tela)

            for pu in powerups:
                pu.desenhar(tela)

            jogador.desenhar(tela)
            
            grupo_explosoes.update()
            grupo_explosoes.draw(tela)

            txt_pontos = fonte_hud.render(f"Pontos: {pontuacao}", True, AMARELO_PONTOS)
            txt_vidas = fonte_hud.render(f"Vidas: {vidas}", True, VERMELHO_TEXTO)
            txt_dificuldade = fonte_hud.render(f"Dificuldade: {dificuldade}", True, BRANCO)

            tela.blit(txt_pontos, (20, 20))
            tela.blit(txt_vidas, (20, 50))
            tela.blit(txt_dificuldade, (LARGURA_TELA - 200, 20))

            if tempo_lento > 0:
                txt_efeito = fonte_hud.render("EFEITO: LENTIDÃO ATIVA!", True, AZUL_POWERUP)
                tela.blit(txt_efeito, (LARGURA_TELA // 2 - 110, 20))

        elif estado_jogo == "GAME_OVER":
            overlay = pygame.Surface((LARGURA_TELA, ALTURA_TELA))
            overlay.set_alpha(190)
            overlay.fill((10, 0, 10))
            tela.blit(overlay, (0, 0))

            grupo_explosoes.update()
            grupo_explosoes.draw(tela)

            desenhar_texto_centralizado(tela, "GAME OVER", fonte_titulo, VERMELHO_TEXTO, -80)
            desenhar_texto_centralizado(tela, f"Pontuação Final: {pontuacao}", fonte_hud, BRANCO, -10)
            desenhar_texto_centralizado(tela, f"Recorde Atual: {high_score}", fonte_hud, AMARELO_PONTOS, 20)
            desenhar_texto_centralizado(tela, "Pressione 'R' para retornar ao Menu", fonte_subtitulo, BRANCO, 80)

        pygame.display.flip()
        relogio.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()