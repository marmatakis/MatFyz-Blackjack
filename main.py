import ctypes
import json
import os
import random
import sys
import time

import matplotlib
import matplotlib.backends.backend_agg as agg
import matplotlib.pyplot as plt
import numpy as np
import pygame
from matplotlib import font_manager
from scipy.interpolate import make_interp_spline

# Suits, card values and chip amounts in global variables for reference and iteration
suits = ['H', 'D', 'S', 'C']
cardValues = { # Mostly used to iterate over possible cards, less for card Value
    '2': 2,
    '3': 3,
    '4': 4,
    '5': 5,
    '6': 6,
    '7': 7,
    '8': 8,
    '9': 9,
    '10': 10,
    'K': 10,
    'Q': 10,
    'J': 10,
    'A': -1,
} 
chips = [10, 20, 50, 100] # Used to find index of a chip value


def resourcePath(relativePath):
    """Get resource path from base path"""
    try:
        basePath = sys._MEIPASS
    except:  # noqa: E722
        basePath = os.path.abspath('.')
    return os.path.join(basePath, relativePath)

def getSavePath(filename):
  """Get compiled app save path"""
  appData = os.getenv('APPDATA') or os.path.expanduser('~')
  saveDir = os.path.join(appData, 'MatFyz-BlackJack') 
  os.makedirs(saveDir, exist_ok=True)
  return os.path.join(saveDir, filename)

def loadStats():
  """Load stats file regardless of directory"""
  saveFile = getSavePath('stats.json')
  if os.path.exists(saveFile):
    with open(saveFile, 'r') as r:
      return json.load(r)
  return []

class Card:
    """The card class containing value and name, representation in memory"""

    def __init__(self, name: str):
        self.value = cardValues[name[1:]]
        self.name = name

    def __repr__(self):
        return self.name

class Hand:
    """Hand class containing multiple Cards (the dealer's or player's)"""

    def __init__(self, cards: list[Card], firstCardHidden=False):
        self.cards = cards
        self.total = 0
        self.firstCardHidden = firstCardHidden
        self.setTotal()

    def __repr__(self):
        """Hey, __repr__ function from the lectures is actually very useful for debugging"""
        return ' '.join([card.name for card in self.cards])
    
    def addCard(self, card: Card):
        """Add card to the hand cards & calc total"""
        self.cards.append(card)
        self.setTotal()

    def setTotal(self):
        """Set the value total of all cards, accounting for aces rule"""
        self.total = 0
        aces = 0
        for i, card in enumerate(self.cards):
            # Don't count the total if first dealer card is hidden
            if self.firstCardHidden and i == 0: 
                continue
            cardVal = card.value
            if cardVal != -1: # Card is not an ace
                self.total += cardVal
            else:
                aces += 1 # Add 1 to ace count if ace

        for i in range(aces): # Count hand total dynamically
            if self.total + 11 < 21:
                self.total += 11
            else:
                self.total += 1

    def revealCard(self):
        """Reveal the first card and count total"""
        self.firstCardHidden = False
        self.setTotal()


class Deck:
    """A deck of 52 cards"""

    def __init__(self):
        self.cards = []
        self.setDeckCards()

    def setDeckCards(self):
        """Add 52 cards from all possible combinations"""
        for s in suits:
            for key in cardValues:
                self.cards.append(Card(s + key))

class Shoe:
    """Shoe consisting of multiple decks"""

    def __init__(self, deckN: int):
        self.cards = []
        self.cardAmount = 0
        self.setDecks(deckN)
        self.shuffle()

    def dealCard(self):
        """Remove the 1st card from the shoe and return it"""
        card = self.cards[0]
        self.cards.pop(0)
        self.cardAmount -= 1
        return card

    def setDecks(self, deckN: int):
        """Set some amount of shoe decks"""
        for i in range(deckN):
            deck = Deck()
            self.cards += deck.cards
        self.cardAmount = deckN * 13

    def shuffle(self):
        """Shuffle the shoe"""
        random.shuffle(self.cards)

class Game:
    """The game class, handling all of the actual card operations or the 'game' from the 'game-view' model"""

    def __init__(self):
        self.status = 'start'  # influences what can currently be executed
        self.nextStatus = 'playerTurn'  # the status after some animation
        self.lastRoundStatus = 'SELECT YOUR BET'  # text shown after round has ended
        self.shoe = Shoe(6)  # a 6 deck shoe, but can be arbitrary
        self.dealerHand = Hand(cards=[])
        self.playerHand = Hand(cards=[])
        self.handBet = 10
        self.timer = 0  # for specific delays of X seconds between events
        self.hitTimeout = 0 # timeout to prevent hit spam, breaks the game
        
        stats = loadStats()
        self.balance = stats[-1] if stats else 100 # Set the last balance from stats

        pygame.init()
        self.sounds = Sounds()
        self.setWindowSettings()
        self.ui = UI(game=self)
        # amounts displayed to the player (without flipped cards)
        self.displayedPlayerTotal = 0
        self.displayedDealerTotal = 0

    def handleHit(self):
        """Handles the hit action, exists to accomodate pressing 'H' on the keyboard.
        One key press accounts for 3 different actions we have buttons for"""
        if self.hitTimeout + 0.5 > time.time():
            return
        
        if self.status == 'start':
            self.ui.startButton.flash()
            self.status = 'startButtonAnimation'
            self.timer = time.time()
        elif self.status == 'waiting':
            self.ui.startButton.flash()
            self.status = 'newRoundButtonAnimation'
            self.timer = time.time()
        elif self.status == 'playerTurn':
            self.hit()
            self.ui.hitButton.flash()
        elif self.status == 'betting':
            if self.ui.chips.chip is None: # Set the bet to the previous bet amount if chip is None
                self.ui.chips.setChip(self.ui.bettingChips.handChips[chips.index(self.handBet)])
            self.dealerHand = Hand(cards=[])
            self.playerHand = Hand(cards=[])
            self.confirmBet()
    
    
    def handleStand(self):
        """Handles the stand action"""
        if self.status == 'playerTurn':
            self.status = 'standButtonAnimation'
            self.ui.standButton.flash()
            self.timer = time.time()

    def run(self):
        """Main game init function"""
        self.clock = pygame.time.Clock()
        self.running = True
        while self.running: # Main game loop
            dt = min(
                self.clock.tick(120) / 1000.0, 0.05
            )  # Set the clock Dt for animations\
        
            # print(f'FPS {self.clock.get_fps():.1f}, {game.status}')
            
            # Different cases on what to do next depending on current game status

            if self.status == 'standButtonAnimation' and self.timer + 0.3 < time.time():
                self.status = 'playerTurn'
                self.stand()
                
            if self.status == 'startButtonAnimation' and self.timer + 0.3 < time.time():
                self.status = 'waiting'
                self.startRound()
                
            if self.status == 'newRoundButtonAnimation' and self.timer + 0.3 < time.time():
                self.status = 'waiting'
                self.startRound()
                
            if self.status == 'tieDelay' and self.timer + 1.5 < time.time():
                self.finishRound('tie')
                
            if self.status == 'dealAnimation' and self.timer + 1.5 < time.time():
                self.dealerHand.addCard(self.shoe.dealCard())
                self.status = 'waiting'
                self.stand()
                
            if self.status == 'moveToPlayerAnimation':
                if self.ui.chips.chip is None:
                    self.status = 'finishAnimation'
                    continue
                self.ui.chips.chip.speed = 400
                self.ui.chips.chip.setTarget(
                    self.ui.bettingChips.chipPositions[chips.index(self.ui.chips.chip.val)]
                )
            
            if self.status == 'moveToPlayer' and self.timer + 1 < time.time(): self.ui.chips.moveToPlayer()
            if self.status == 'moveToDealer' and self.timer + 1 < time.time(): self.ui.chips.moveToDealer()
            
            if self.status == 'hitAnimation' and self.timer + 0.5 < time.time():
                newCard = self.shoe.dealCard()
                self.playerHand.addCard(newCard)
                if self.playerHand.total > 21:
                    self.checkGameStatus()
                self.status = 'playerTurn'
                self.hitTimeout = time.time()
            
            if self.status == 'finishAnimation' and self.timer + 1 < time.time():
                self.status = 'waiting'
                
            # Automatically stand on 21 or more once cards are revealed
            if (self.status == 'playerTurn'
                and self.ui.texts.calcTotal(self.ui.cards.playerCards) >= 21):
                self.stand()
            
            # Check the game status if the dealer won't hit any more, finish the game
            if (self.ui.texts.calcTotal(self.ui.cards.dealerCards) > 16
                and self.status == 'dealerTurn'):
                self.checkGameStatus()
            
            for event in pygame.event.get(): # Handle all game events
                if event.type == pygame.QUIT: self.running = False

                # -- Handling key press events
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_h:  # Do main action on H
                        self.handleHit()
                    elif event.key == pygame.K_s:  # Stand on S
                        self.handleStand()
                    elif event.key == pygame.K_v:  # Take a screenshot on V
                        pygame.image.save(self.ui.screen, 'screenshot.png')
                # -- End of handling key press events

                # -- Handling mouse click events
                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    if (self.status == 'waiting' and self.ui.statsRect != None
                        and self.ui.statsRect.collidepoint(event.pos)):
                        game.status = 'stats'
                        game.ui.chart = UI.Chart(
                            loadStats(), ui=game.ui
                        )
                    elif (self.status == 'stats' and self.ui.backRect != None 
                          and self.ui.backRect.collidepoint(event.pos)):
                        game.status = 'waiting'

                    if ((self.status in {'waiting', 'start'} and self.ui.startRect != None and self.ui.startRect.collidepoint(event.pos)) 
                    or (self.status == 'playerTurn' and self.ui.hitRect != None and self.ui.hitRect.collidepoint(event.pos))):
                        self.handleHit()
                        continue
                    elif (self.status == 'playerTurn' and self.ui.standRect != None
                        and self.ui.standRect.collidepoint(event.pos)):
                        self.handleStand()
                        continue

                    if self.status == 'betting':
                        # go through each chip and check if its clicked
                        for chip in self.ui.bettingChips.handChips:
                            if not chip.rect.collidepoint(event.pos):
                                continue
                            if chip.val != self.handBet or self.lastRoundStatus != 'TIE!':
                                self.handBet = chip.val
                                self.ui.chips.setChip(chip)
                            self.handleHit()
                # -- End of handling mouse click events
            self.ui.render(dt=dt)
            
        self.quit()

    def setWindowSettings(self):
        """Basic window settings and dpi scaling so window is about same size on any display"""
        pygame.display.set_caption('MatFyz Blackjack')
        pygame.display.set_icon(pygame.image.load(resourcePath('assets/sprites/icon.png')))

        if sys.platform != 'win32':
            return # Not much I can do here to test if not Windows
        myappid = 'marmatakis.matfyzblackjack.0.0'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except AttributeError:
            pass
            
    def quit(self):
        """Quit function of pygame"""
        pygame.quit()

    def addToBalance(self, amount: int):
        """Add some amount to player balance"""
        self.balance += amount

    def startRound(self):
        """Start the round, start betting"""
        assert self.status == 'waiting'
        game.status = 'betting'
        self.ui.bettingChips.moveToDeck('betting')
        for i, chip in enumerate(self.ui.bettingChips.handChips):
            chip.hoverEnabled = True
        
    def confirmBet(self):
        """Confirms the bet, start player turn and hide chips"""
        print(self.handBet)
        if self.handBet > self.balance:
            self.balance = 1000
        self.playerTurn()
        self.ui.bettingChips.hideChips('playerTurn')

    def playerTurn(self):
        """Start the player's turn and deal cards to both dealer and player"""
        self.status = 'betting'
        self.balance -= self.handBet
        self.dealerHand = Hand(
            [self.shoe.dealCard(), self.shoe.dealCard()], firstCardHidden=True
        )
        self.status = 'playerTurn'
        self.playerHand = Hand([self.shoe.dealCard(), self.shoe.dealCard()])

    def hit(self):
        """Player hit, start hit animation"""
        self.status = 'hitAnimation'
        self.timer = time.time()

    def stand(self):
        """Player stand, let the dealer execute his play"""
        self.status = 'dealerTurn'
        if self.dealerHand.firstCardHidden: # First card is hidden, so reveal it
            self.dealerHand.revealCard()

        # Implementation of house/dealer rules - stand on 17+, hit on <16
        if self.dealerHand.total <= 16:
            self.status = 'dealAnimation'
            self.timer = time.time()
        else:
            self.checkGameStatus()

    def recordBalance(self):
        """Save the balance to save json file"""
        saveFile = getSavePath('stats.json')
        stats = []

        if os.path.exists(saveFile):
            with open(saveFile, 'r') as r:
                stats = json.load(r)
        stats.append(self.balance)
        # Add to pre-existing stats and dump it into the json
        with open(saveFile, 'w') as w:
            json.dump(stats, w, indent=2)

    def payoutWinnings(self, bet: int, condition: str):
        """Payout the player's bet with specific condition"""
        self.status = 'payout'
        match condition:
            case 'blackjack':
                self.lastRoundStatus = f'BLACKJACK! +{bet * 3 / 2}$'
                self.addToBalance(bet + bet * 3 / 2)
            case 'win':
                self.status = 'moveToPlayer'
                self.lastRoundStatus = f'WIN! +{bet}$'
                self.addToBalance(2 * bet)
                self.recordBalance()
                return
            case 'doubleWin':
                self.lastRoundStatus = f'DOUBLE WIN! -{2 * bet}$'
                self.addToBalance(4 * bet)
            case 'tie':
                self.lastRoundStatus = 'TIE!'
                self.addToBalance(bet)
                
            case 'loss':
                self.lastRoundStatus = f'LOSS :(  -{bet}$'
                self.status = 'moveToDealer'
                self.recordBalance()
                return
        self.recordBalance()
        self.status = 'finishAnimation'

    def finishRound(self, condition: str):
        """Finish the round via payout"""
        self.payoutWinnings(self.handBet, condition)
        self.timer = time.time()

    def checkGameStatus(self):
        """Check the game status and finish the round if done"""
        playerTotal = self.ui.texts.calcTotal(self.ui.cards.playerCards)
        dealerTotal = self.ui.texts.calcTotal(self.ui.cards.dealerCards)

        if playerTotal == 0:
            return True
        
        if playerTotal != self.playerHand.total or dealerTotal != self.dealerHand.total:
            return False

        if playerTotal == 21 and dealerTotal != 21 and len(self.playerHand.cards) == 2:
            self.finishRound('blackjack')
            return False
        if playerTotal == dealerTotal:
            self.status = 'tieDelay'
            self.timer = time.time()
            return False
        if playerTotal > 21:
            self.finishRound('loss')
            return False
        if dealerTotal > 21:
            self.finishRound('win')
            return False
        if dealerTotal == 0:
            return True
        if playerTotal > dealerTotal:
            self.finishRound('win')
            return False
        if dealerTotal > playerTotal:
            self.finishRound('loss')
            return False

class Sounds:
    """Sounds for playing different sounds"""

    def __init__(self):
        pygame.mixer.init()
        self.dealSound = pygame.mixer.Sound(resourcePath('assets/sounds/deal.mp3'))
        self.flipSound = pygame.mixer.Sound(resourcePath('assets/sounds/flip.mp3'))
        self.flipSound.set_volume(0.8)
        self.chipSound = pygame.mixer.Sound(resourcePath('assets/sounds/chip.mp3'))
        self.chipSound.set_volume(0.5)
        self.music = pygame.mixer.Sound(resourcePath('assets/sounds/music.mp3'))
        self.music.set_volume(0.1)
        self.music.play()
        
        self.victorySound = pygame.mixer.Sound(resourcePath('assets/sounds/victory.mp3'))
        self.lossSound = pygame.mixer.Sound(resourcePath('assets/sounds/loss.mp3'))
    
    def deal(self):
        """"Play the deal sound"""
        if self.dealSound.get_num_channels() > 0:
            return
        self.dealSound.play()
    def flip(self):
        """"Play the flip sound"""
        if self.flipSound.get_num_channels() > 0:
            return
        self.flipSound.play()
    def chip(self):
        """"Play the chip sound"""
        if self.chipSound.get_num_channels() > 0:
            return
        self.chipSound.play()
    def victory(self):
        """"Play the victory sound"""
        self.victorySound.play()
    def loss(self):
        """"Play the loss sound"""
        self.lossSound.play()

class Texts:
    """Texts class for the UI"""

    class Fonts:
        """Fonts class for storing different fonts"""

        def __init__(self, ui):
            self.fontRegular = pygame.font.Font(resourcePath('assets/fonts/Unbounded-Regular.ttf'), ui.s(16))
            self.fontSemiBold = pygame.font.Font(resourcePath('assets/fonts/Unbounded-SemiBold.ttf'), ui.s(23))
            self.fontBold = pygame.font.Font(resourcePath('assets/fonts/Unbounded-Bold.ttf'), ui.s(28))

    class Text:
        """Text class for one singular text"""

        def __init__(
            self,
            text: str,
            font: pygame.font.Font,
            color: tuple,
            centerx: int,
            top: int,
        ):
            self.text = text
            self.color = color
            self.centerx = centerx
            self.top = top
            self.textObj = font.render(text, True, color)
            self.textSurface = self.textObj.get_rect(centerx=centerx, top=top)

    def __init__(self, texts: list[Text], screen, ui):
        self.texts = texts
        self.screen = screen
        self.ui = ui

    def calcTotal(self, cards):
        """Calc the displayed total of the cards, not actual"""
        total = 0
        aces = 0
        for i, card in enumerate(cards):
            if card.hidden:
                continue
            cardVal = cardValues[str(card.name)[1:]]
            if cardVal != -1:
                total += cardVal
            else:
                aces += 1

        for i in range(aces):
            if total + 11 < 21:
                total += 11
            else:
                total += 1
        return total

    def render(self):
        """Render all of the texts"""
        newTexts = self.texts.copy()
        
        # Handles individual scenarios of showing specific texts
        if game.status == 'stats':
            newTexts.append(Texts.Text(
                'STATS',
                self.ui.fonts.fontSemiBold,
                (255, 255, 255),
                self.ui.width / 2 + self.ui.s(32),
                self.ui.s(58),
            ))

        if game.status == 'betting' or (game.status == 'bettingChipsAnimation' and game.nextStatus == 'betting'):
            newTexts.append(Texts.Text(
                'SELECT YOUR BET',
                self.ui.fonts.fontSemiBold,
                (255, 255, 255),
                self.ui.width / 2,
                self.ui.s(220),
            ))
        if game.status != 'stats' and (
            game.status
            in {'moveToDealerAnimation', 'waiting',
                'finishAnimation', 'moveToPlayerAnimation', 'newRoundButtonAnimation'}
            or game.nextStatus in {'moveToPlayerAnimation', 'finishAnimation'}
        ):
            newTexts.append(
                Texts.Text(
                    f'{game.lastRoundStatus}',
                    self.ui.fonts.fontSemiBold,
                    (255, 255, 255),
                    self.ui.width / 2,
                    self.ui.s(220),
                )
            )

        if game.status not in {'stats', 'betting', 'waiting',
            'bettingChipsAnimation', 'moveToDealerAnimation',
            'moveToPlayerAnimation','finishAnimation', 'disgardAnimation', 'start', 'newRoundButtonAnimation', 'startButtonAnimation', 'chipMoveAnimation'
        } and game.nextStatus not in {'moveToPlayerAnimation'}:
            playerHandTotal = self.calcTotal(game.ui.cards.playerCards)
            dealerHandTotal = self.calcTotal(game.ui.cards.dealerCards)
            game.displayedPlayerTotal = playerHandTotal
            game.displayedDealerTotal = dealerHandTotal
            newTexts.append(Texts.Text(
                str(playerHandTotal),
                self.ui.fonts.fontBold,
                (255, 255, 255),
                self.ui.width / 2 + self.ui.s(23),
                self.ui.s(242),
            ))
            newTexts.append(Texts.Text(
                str(dealerHandTotal),
                self.ui.fonts.fontBold,
                (255, 255, 255),
                self.ui.width / 2 + self.ui.s(43),
                self.ui.s(35),
            ))
            newTexts.append(Texts.Text(
                'DEALER',
                self.ui.fonts.fontRegular,
                (255, 255, 255),
                self.ui.width / 2 - self.ui.s(27),
                self.ui.s(39),
            ))
            newTexts.append(Texts.Text(
                'YOU',
                self.ui.fonts.fontRegular,
                (255, 255, 255),
                self.ui.width / 2 - self.ui.s(27),
                self.ui.s(245),
            ))


        newTexts.append(Texts.Text(
            f'{game.balance}$',
            self.ui.fonts.fontSemiBold,
            (237, 218, 53),
            self.ui.s(60),
            self.ui.s(460),
        ))

        for text in newTexts:
            self.screen.blit(text.textObj, text.textSurface)

class UI:
    """UI class handling all things visual"""

    def __init__(self, game):
        if sys.platform == 'win32':
            try:
                self.scale = ctypes.windll.user32.GetDpiForSystem() / 96.0
            except AttributeError:
                self.scale = 1.0
        else:
            self.scale = 1.0

        self.game = game
        self.base_width, self.base_height = 500, 500
        self.width = round(self.base_width * self.scale)
        self.height = round(self.base_height * self.scale)
        self.screen = pygame.display.set_mode((self.width, self.height))
        self.background = pygame.image.load(resourcePath('assets/sprites/table.jpg')).convert()
        self.background = pygame.transform.smoothscale(
            self.background, (self.width, self.height)
        )
        
        self.gameLogo = pygame.image.load(resourcePath('assets/sprites/logo.png'))
        self.gameLogo = pygame.transform.smoothscale(
            self.gameLogo, (self.s(300), self.s(300))
        )
        
        self.fonts = Texts.Fonts(self)

        self.texts = Texts([], screen=self.screen, ui=self)
        self.hitRect = None
        self.standRect = None
        self.doubleRect = None
        self.shoe = UI.Shoe((self.s(390), self.s(30)), length=4, ui=self)
        self.cards = UI.Cards(self, [], [])

        self.chips = UI.Chips(handChips=[], ui=self)

        chip10 = self.Chip(
            val=10,
            position=(self.s(115), self.s(560)),
            target=(self.s(115), self.s(560)),
            ui=self,
            hoverEnabled=True
        )
        chip20 = self.Chip(
            val=20,
            position=(self.s(185), self.s(560)),
            target=(self.s(185), self.s(560)),
            ui=self,
            hoverEnabled=True
        )
        chip50 = self.Chip(
            val=50,
            position=(self.s(255), self.s(560)),
            target=(self.s(255), self.s(560)),
            ui=self,
            hoverEnabled=True
        )
        chip100 = self.Chip(
            val=100,
            position=(self.s(325), self.s(560)),
            target=(self.s(325), self.s(560)),
            ui=self,
            hoverEnabled=True
        )

        self.bettingChips = UI.Chips(
            handChips=[chip10, chip20, chip50, chip100], ui=self
        )

        for chip in self.bettingChips.handChips:
            chip.speed = 300

        self.startButton = UI.Button(
            'start', (self.width / 2 - self.s(40), self.s(432)), ui=self
        )
        self.startRect = self.startButton.rect

        self.statsButton = UI.Button('stats', (self.s(390), self.s(432)), ui=self)
        self.statsRect = self.statsButton.rect
        self.backButton = UI.Button('back', (self.s(390), self.s(432)), ui=self)
        self.backRect = self.backButton.rect
        self.statsIcon = pygame.image.load(resourcePath('assets/sprites/stats.png')).convert_alpha()
        self.statsIcon = pygame.transform.smoothscale(
            self.statsIcon, (self.s(35), self.s(35))
        )
        self.statsIconRect = self.statsIcon.get_rect(
            topleft=(self.width / 2 - self.s(57), self.s(50))
        )

        self.standButton = UI.Button(
            'stand', (self.width / 2 - self.s(97), self.s(432)), ui=self
        )
        self.standRect = self.standButton.rect
        self.hitButton = UI.Button(
            'hit', (self.width / 2 + self.s(10), self.s(432)), ui=self
        )
        self.hitRect = self.hitButton.rect

        self.chart = UI.Chart([1000], ui=self)

    class Chart:
        """Chart class for displaying the statistics graph"""

        def __init__(self, balances: list, ui):
            self.ui = ui

            # Lots of visual matplotlib changes
            # Matplotlib :D
            matplotlib.use('Agg')
            unbounded = font_manager.FontProperties(
                fname=resourcePath('assets/fonts/Unbounded-Medium.ttf'), size=self.ui.s(12)
            )

            dpi = 100
            fig, axis = plt.subplots(
                figsize=(self.ui.s(430) / dpi, self.ui.s(330) / dpi), dpi=dpi
            )
            fig.patch.set_alpha(0.0)
            axis.patch.set_alpha(0.0)

            x = np.arange(len(balances))
            y = np.array(balances)

            if len(balances) >= 4:
                xPlot = np.linspace(x.min(), x.max(), 300)
                spline = make_interp_spline(x, y, k=3)
                yPlot = spline(xPlot)
            else:
                xPlot, yPlot = x, y

            axis.plot(
                xPlot,
                yPlot,
                color='#3aa7ca',
                linewidth=3.5 * self.ui.scale,
                solid_capstyle='round',
                solid_joinstyle='round',
            )

            yBottom = min(yPlot) - (max(yPlot) - min(yPlot)) * 0.1
            axis.fill_between(xPlot, yPlot, yBottom, color='#3aa7ca', alpha=0.3)
            axis.set_ylim(bottom=yBottom)

            for spine in axis.spines.values():
                spine.set_visible(False)
            axis.tick_params(colors='white', length=0)
            axis.xaxis.get_major_locator().set_params(integer=True)

            for label in axis.get_xticklabels() + axis.get_yticklabels():
                label.set_fontproperties(unbounded)

            plt.tight_layout()
            canvas = agg.FigureCanvasAgg(fig)
            canvas.draw()
            rawData = canvas.buffer_rgba()
            size = canvas.get_width_height()

            plt.close(fig)
            self.surface = pygame.image.frombuffer(
                rawData, size, 'RGBA'
            ).convert_alpha()
            
        def blit(self):
            """Render the chart"""
            self.ui.screen.blit(self.surface, (self.ui.s(35), self.ui.s(100)))
    
    class Chip:
        """Visual chip representation in the UI"""

        def __init__(self, val: int, position: tuple, target: tuple, ui, hoverEnabled=False, hoverDelay=0, fadeSpeed=0.15):
            vals = {10: 'green', 20: 'blue', 50: 'yellow', 100: 'red'}
            self.position = pygame.math.Vector2(position)
            self.target = pygame.math.Vector2(target)

            self.isMoving = self.position != self.target
            self.speed = 600

            self.ui = ui
            self.val = val
            self.obj = pygame.image.load(
                resourcePath(f'assets/sprites/chips/{vals[val]}.png')
            ).convert_alpha()
            self.obj = pygame.transform.smoothscale(self.obj, (ui.s(70), ui.s(70)))
            self.rect = self.obj.get_rect(topleft=self.position)
            
            self.hoverChip = self.obj.copy()
            self.hoverEnabled = hoverEnabled
            # Pre-render the brighter version of the chip & set settings
            self.hoverChip.fill((20, 20, 20), special_flags=pygame.BLEND_RGB_ADD)
            self.hoverDelay = hoverDelay
            self.fadeSpeed = fadeSpeed
            self.hoverStartTime = None
            self.hoverProgress = 0.0

        def blit(self):
            """Render the chip with current hover status"""
            now = pygame.time.get_ticks()
            isHovering = self.rect.collidepoint(pygame.mouse.get_pos()) # Check if hover
            if isHovering and self.hoverEnabled: # Calculate the hover time, fade and delay
                if self.hoverStartTime is None:
                    self.hoverStartTime = now
                if now - self.hoverStartTime >= self.hoverDelay:
                    self.hoverProgress = min(1.0, self.hoverProgress + self.fadeSpeed)
            else:
                self.hoverStartTime = None
                self.hoverProgress = max(0.0, self.hoverProgress - self.fadeSpeed)
            self.ui.screen.blit(self.obj, self.rect)
            if self.hoverProgress > 0: # Render the hoverChip if currently hovering
                self.hoverChip.set_alpha(int(255 * self.hoverProgress))
                self.ui.screen.blit(self.hoverChip, self.rect)

        def update(self, dt):
            """Update the the chip's position according to target and dt"""
            if not self.isMoving:
                return

            self.position = self.position.move_towards(self.target, self.speed * dt)
            self.rect.topleft = self.position
            if self.position == self.target:
                self.isMoving = False
    
                if game.status == 'chipMoveAnimation':
                    game.status = 'betting'
                
                if game.status == 'moveToDealerAnimation':
                    game.status = 'finishAnimation'
                    self.ui.chips.chip = None
                    
                if (game.status == 'moveToPlayerAnimation' and self not in self.ui.bettingChips.handChips):
                    game.status = 'finishAnimation'
                    self.ui.bettingChips.hideChips('finishAnimation')
                    self.ui.chips.chip = None

                if (game.status == 'bettingChipsAnimation' and self in self.ui.bettingChips.handChips):
                    game.status = game.nextStatus
                if self == self.ui.chips.animChip:
                    self.ui.chips.animChip = None

        def setTarget(self, target):
            """Set the chip's position target"""
            self.target = pygame.math.Vector2(target)
            self.isMoving = self.position != self.target
            
        def setPosition(self, position):
            """Set the chip's position forcefully"""
            self.position = pygame.math.Vector2(position)
            self.rect.topleft = self.position
            self.isMoving = self.position != self.target
            
    class Chips:
        """A collection of multiple UI Chips, used for manipulation of multiple Chips"""

        def __init__(self, ui, handChips=[]):  # noqa: B006
            self.ui = ui
            self.handChips = handChips
            self.chip = None
            self.animChip = None
            self.position = (self.ui.s(37), self.ui.s(195))
            self.chipPositions = [
                (self.ui.s(115 + i * 70), self.ui.s(420)) for i in range(4)
            ]
            self.chipHiddenPositions = [
                (self.ui.s(115 + i * 70), self.ui.s(560)) for i in range(4)
            ]
            

        def moveToDealer(self):
            """Move the betting chip to the dealer"""
            if self.chip is None:
                return
            self.chip.speed = 400
            self.chip.setTarget((self.ui.s(-80), self.ui.s(195)))
            game.status = 'moveToDealerAnimation'

        def moveToPlayer(self):
            """The player has won, so move the won chip to the player"""
            self.ui.bettingChips.moveToDeck('moveToPlayerAnimation')
            for i, chip in enumerate(self.ui.bettingChips.handChips):
                chip.hoverEnabled = False
            game.sounds.victory()

        def setChip(self, chip):
            """Set the the current chip on the table to something new with anim"""
            game.status = 'chipMoveAnimation'
            game.confirmBet()
            if self.chip is not None: 
                # Fallback if a chip exists on the table, animate it to the dock
                self.animChip = self.chip
                self.animChip.setTarget(
                    self.ui.bettingChips.chipPositions[chips.index(game.handBet)]
                )
            # Create the new chip and move it to the betting position on the table
            newChip = UI.Chip(chip.val, chip.position, target=self.position, ui=self.ui)
            self.chip = newChip

        def moveToDeck(self, status):
            """Move all the betting chips to the screen with anim"""
            self.ui.game.status = 'bettingChipsAnimation'
            self.ui.game.nextStatus = status
            for i, chip in enumerate(self.handChips):
                chip.setTarget(self.chipPositions[i])

        def hideChips(self, status):
            """Hide all the chips below the screen with anim"""
            self.ui.game.status = 'bettingChipsAnimation'
            self.ui.game.nextStatus = status
            for i, chip in enumerate(self.handChips):
                chip.setTarget(self.chipHiddenPositions[i])

        def update(self, dt):
            """Update the chip's position and render it"""
            # self.chip can become None during update(), so we check for it
            if self.animChip is not None:
                self.animChip.update(dt)
                if self.animChip is not None:
                    self.animChip.blit()
            if self.chip is not None:
                self.chip.update(dt)
                if self.chip is not None:
                    self.chip.blit()

            if self.handChips != []:
                for chip in self.handChips:
                    chip.update(dt)
                    chip.blit()

    class Card:
        """Card class in the UI, used to display the card visually"""

        def __init__(
            self, position: tuple, target: tuple, name: str, img: str, ui, hidden=False
        ):
            self.position = pygame.math.Vector2(position)
            self.target = pygame.math.Vector2(target)
            self.isMoving = self.position != self.target
            self.speed = 700

            self.obj = pygame.image.load(
                resourcePath(f'assets/sprites/cards/{img}.png')
            ).convert_alpha()
            self.obj = pygame.transform.smoothscale(self.obj, (ui.s(90), ui.s(120)))
            self.img = img
            self.hidden = hidden
            self.dealerCard = False
            self.ui = ui
            self.name = name

        def update(self, dt):
            """Update the card's position according to target, speed & dt"""
            if not self.isMoving:
                return
            self.position = self.position.move_towards(self.target, self.speed * dt)
            if self.position == self.target: # Moving ended
                if game.status == 'dealerCardAnimation': # 1st part of dealer card anim ended
                    # play the 2nd part of the dealer card animation
                    self.setImg(self.name)
                    self.dealerCard = False
                    game.status = 'dealerCardAnimation2'
                    self.setTarget(self.ui.cards.dealerPositions[1][0])
                    return
                if game.status == 'dealerCardAnimation2': # 2nd part of dealer card anim ended
                    game.sounds.flip()
                    game.status = 'playerTurn'
                    game.stand()
                if self.hidden and not self.dealerCard: # Flip card if it is new
                    game.sounds.flip()
                    self.setImg(self.name)
                    self.hidden = False
                    self.speed = 200
                self.isMoving = False

        def setImg(self, name):
            """Set the card's displayed face image"""
            self.obj = pygame.image.load(
                resourcePath(f'assets/sprites/cards/{name}.png')
            ).convert_alpha()
            self.obj = pygame.transform.smoothscale(
                self.obj, (self.ui.s(90), self.ui.s(120))
            )

        def setTarget(self, target):
            """Set the target position to animate"""
            self.target = pygame.math.Vector2(target)
            self.isMoving = self.position != self.target
            game.sounds.deal() # play the card moving sound

        def setPosition(self, position):
            """Set the card's position without anim"""
            self.position = pygame.math.Vector2(position)
            self.isMoving = self.position != self.target

        def blit(self):
            """Render the card"""
            self.ui.screen.blit(self.obj, self.position)

    class Cards:
        """Cards class containing individual Cards, used to manipulate many at the same time"""

        def __init__(
            self, ui, playerCards: list[Card] = [], dealerCards: list[Card] = []  # noqa: B006
        ):
            self.playerCards = []
            self.dealerCards = []
            self.playerCardNames = []
            self.dealerCardNames = []
            self.dealerCardHidden = True
            self.ui = ui

            # Calculations of card positions that slowly move to the left to compensate for horizontal space
            # We could also do this on the spot, but the memory needed is not much, so we do it here
            # With a list comprehension :)
            self.playerPositions = [
                [
                    (
                        self.ui.width / 2
                        + self.ui.s(40 * i)
- self.ui.s(22 * x)
- self.ui.s(40),
                        self.ui.s(275),
                    )
                    for i in range(8)
                ]
                for x in range(8)
            ]
            self.dealerPositions = [
                [
                    (
                        self.ui.width / 2
                        + self.ui.s(40 * i)
- self.ui.s(22 * x)
- self.ui.s(40),
                        self.ui.s(70),
                    )
                    for i in range(8)
                ]
                for x in range(8)
            ]
        
        def update(self, dt, dealerCards, playerCards, dealerCardHidden):
            """Update both dealer and player cards to actual cards and render them on screen"""
            dealerCards = dealerCards.copy()
            if playerCards != self.playerCardNames:
                if (
                    len(playerCards) <= len(self.playerCardNames)
                    and self.playerCardNames[: len(playerCards)] != playerCards
                ) or playerCards == []:
                    self.removePlayerCards()
                self.addPlayerCards(playerCards)

            # Show the first card when dealerCardHidden changes
            if self.dealerCardHidden != dealerCardHidden and len(dealerCards) > 0:
                self.dealerCardHidden = dealerCardHidden
                self.addDealerCards(dealerCards, firstCardHidden=dealerCardHidden)

            if dealerCards != self.dealerCardNames:
                # Remove all cards if needed to fully replace dealer cards
                if (
                    len(dealerCards) <= len(self.dealerCardNames)
                    and self.dealerCardNames[: len(dealerCards)] != dealerCards
                ) or dealerCards == []:
                    self.removeDealerCards()
                # Add all cards
                self.addDealerCards(dealerCards, firstCardHidden=self.dealerCardHidden)
            self.blit(dt)

        def addPlayerCards(self, cards: list[str]):
            """Add player cards that have not been allocated instances yet"""
            for i, c in enumerate(cards):
                card = None
                initialLen = len(self.playerCardNames)
                if i + 1 > initialLen:
                    # If the card is new, make it hidden and move it from the shoe, then flip it
                    card = UI.Card(
                        (0, 0), (0, 0), img='back_red', name=c, hidden=True, ui=self.ui
                    )
                    self.addPlayerCard(card)
                else:
                    card = self.playerCards[i]

                # Update the card positions appropriately
                totalLen = self.playerCardsLength()
                for j, card in enumerate(self.playerCards):
                    if j + 1 > initialLen:
                        card.setPosition((self.ui.s(390), self.ui.s(10)))
                    card.setTarget(self.playerPositions[totalLen - 1][j])

        def addDealerCards(self, cards: list[str], firstCardHidden=False):
            """Add dealer cards that have not been allocated instances yet"""
            if firstCardHidden:
                self.firstCardHidden = True

            excludeFirstCard = False
            for i, c in enumerate(cards):
                card = None
                initialLen = len(self.dealerCardNames)
                if i + 1 > initialLen: # This means the card is new, add it in the Shoe
                    card = UI.Card(
                        (0, 0), (0, 0), name=c, img='back_red', hidden=True, ui=self.ui
                    ) # Make it the correct side down first
                    if i == 0 and firstCardHidden:
                        card.dealerCard = True
                    self.addDealerCard(card)
                else: # Card is old
                    card = self.dealerCards[i]
                    # Only set card position if its the hidden card, animate it
                    if i == 0 and self.firstCardHidden and not firstCardHidden:
                        self.firstCardHidden = False
                        card.setTarget(
                            (self.ui.width / 2 - self.ui.s(120), self.ui.s(70))
                        )
                        card.speed = 300
                        game.status = 'dealerCardAnimation'
                        excludeFirstCard = True

                self.setDealerPositions(initialLen, excludeFirstCard)

        def setDealerPositions(self, initialLen, excludeFirstCard):
            """Calculate and set dealer card positions"""
            totalLen = self.dealerCardsLength()
            for j, card in enumerate(self.dealerCards):
                if j == 0 and excludeFirstCard: # Don't add the first dealer (hidden) card
                    continue
                if j + 1 > initialLen: # Only set the position if the card is new
                    card.setPosition((self.ui.s(390), self.ui.s(10)))
                card.setTarget(self.dealerPositions[totalLen - 1][j]) # Set the target position of the card
        
        def addPlayerCard(self, card: Card):
            """Add a player card to both playerCards and cardNames"""
            self.playerCards.append(card)
            self.playerCardNames.append(card.name)
        
        def addDealerCard(self, card: Card, append=True):
            """Add a dealer card to dealerCards and dealerCardNames depending on append (hidden card)"""
            self.dealerCards.append(card)
            if append:
                self.dealerCardNames.append(card.name)

        def removeDealerCards(self):
            """Set dealerCards to empty"""
            self.dealerCards = []
            self.dealerCardNames = []

        def removePlayerCards(self):
            """Set playerCards to empty"""
            self.playerCards = []
            self.playerCardNames = []

        def playerCardsLength(self):
            """Return N of player cards"""
            return len(self.playerCardNames)

        def dealerCardsLength(self):
            """Return N of player cards"""
            return len(self.dealerCardNames)

        def blit(self, dt):
            """Update each card position and render it"""
            for card in self.dealerCards + self.playerCards:
                card.update(dt)
                card.blit()

    class Shoe:
        """Visual representation of the Shoe, sits at the top right and consists of multiple cards"""

        def __init__(self, position: tuple, length: int, ui):
            self.position = position
            self.len = length
            self.cards = [
                UI.Card(
                    position=(position[0], position[1] - i * 5),
                    target=(position[0], position[1] - i * 5),
                    name='back_red',
                    img='back_red',
                    ui=ui,
                )
                for i in range(self.len)
            ]

        def setLen(self, len: int):
            """Set the length of the UI shoe"""
            self.len = len

        def blit(self):
            """Render the UI Shoe"""
            for card in self.cards:
                card.blit()

    class Button:
        """Button class with both click events, hover and highlighting effects on key press"""

        def __init__(self, buttonType, position, ui, hoverDelay=0, fadeSpeed=0.15):
            self.buttonType = buttonType
            self.ui = ui
            
            raw = pygame.image.load(
                resourcePath(f'assets/sprites/buttons/{buttonType}.png')
            ).convert_alpha()
            
            self.width = raw.get_width() / raw.get_height() * 55
            self.button = pygame.transform.smoothscale(
                raw, (self.ui.s(self.width), self.ui.s(55))
            )
            self.hoverButton = self.button.copy()
            # Pre-render the brighter version of the button & set settings
            self.hoverButton.fill((12, 12, 12), special_flags=pygame.BLEND_RGB_ADD)
            self.rect = self.button.get_rect(topleft=position)
            self.hoverDelay = hoverDelay
            self.fadeSpeed = fadeSpeed
            self.hoverStartTime = None
            self.hoverProgress = 0.0
            self.flashUntil = 0

        def flash(self, duration=300):
            """Change the button's brigthness for a duration (hover effect)"""
            self.flashUntil = pygame.time.get_ticks() + duration

        def blit(self):
            """Render the button"""
            now = pygame.time.get_ticks()
            isHovering = self.rect.collidepoint(pygame.mouse.get_pos())
            isTriggered = now < self.flashUntil
            # Determine whether it's supposed to render button or brighter button and how bright
            if isHovering or isTriggered:
                if self.hoverStartTime is None:
                    self.hoverStartTime = now
                if isTriggered or (now - self.hoverStartTime >= self.hoverDelay):
                    self.hoverProgress = min(1.0, self.hoverProgress + self.fadeSpeed)
            else:
                self.hoverStartTime = None
                self.hoverProgress = max(0.0, self.hoverProgress - self.fadeSpeed)

            self.ui.screen.blit(self.button, self.rect)
            if self.hoverProgress > 0:
                self.hoverButton.set_alpha(int(255 * self.hoverProgress))
                self.ui.screen.blit(self.hoverButton, self.rect)

    def s(self, val: int):
        """Multiply the value 1-500 to the calculated scale of the screen & its DPI"""
        return round(val * self.scale)

    def render(self, dt):
        """Render the UI wrapper function in the following order of layers: buttons < texts < cards < betting chips < chips"""
        self.screen.blit(self.background, (0, 0))
        
        if self.game.status in {'start', 'startButtonAnimation'}:
            self.screen.blit(self.gameLogo, (self.s(100), self.s(100)))
        
        if self.game.status not in {'stats'}:
            self.shoe.blit()

        if self.game.status in {'playerTurn', 'hitAnimation', 'standButtonAnimation'}:
            self.hitButton.blit()
            self.standButton.blit()

        if self.game.status == 'stats':
            self.screen.blit(self.statsIcon, self.statsIconRect)
            self.backButton.blit()
            self.chart.blit()

        if self.game.status in {'waiting', 'start', 'newRoundButtonAnimation', 'startButtonAnimation'}:
            self.startButton.blit()
        if self.game.status in {'waiting', 'newRoundButtonAnimation'}:
            self.statsButton.blit()

        self.texts.render()

        if self.game.status != 'stats':
            self.cards.update(
                dt,
                self.game.dealerHand.cards,
                self.game.playerHand.cards,
                self.game.dealerHand.firstCardHidden,
            )

        self.bettingChips.update(dt)
        if self.game.status != 'stats':
            self.chips.update(dt)

        pygame.display.flip()

if __name__ == '__main__':
    game = Game()
    game.run()