import time  # noqa: I001
import pygame
import main as blackjack


def testGameFps():
    """
    Test the game's FPS while running over 30 seconds while actually playing
    Modify the game's render function to track FPS, replace it with tracked version
    """
    blackjack.game = blackjack.Game()
    FPS = []
    dips = []
    startTime = time.time()
    
    render = blackjack.game.ui.render
    def trackedRender(dt):
        """A replacement function that mimics game.ui.render but with our desired tracking"""
        fps = blackjack.game.clock.get_fps()
        if fps > 0:
            FPS.append(fps)
            if fps < 30:
                dips.append(fps)
        if time.time() - startTime >= 30:
            pygame.event.post(pygame.event.Event(pygame.QUIT)) # Send message to game to quit and close the window
        render(dt)
        
    blackjack.game.ui.render = trackedRender
    blackjack.game.run()
    averageFPS = sum(FPS) / len(FPS)
    print(f'Average FPS over 30s: {averageFPS}, # of dips: {len(dips)}')
    assert averageFPS >= 60 and len(dips) == 0
    

def testHitSpam():
    """Test repeatedly hitting spam to check whether the game will hand out extra cards"""
    blackjack.game = blackjack.Game()
    timer = time.time()
    while timer + 5 > time.time():
        blackjack.game.handleHit()
    assert blackjack.game.playerHand.total < 30 and blackjack.game.dealerHand.total < 27 # the maximum possible real card totals


def testHandTotal():
    """Test that the hand totals are calculated correctly using the 1/11 aces rule"""
    hand = blackjack.Hand([blackjack.Card('SA'), blackjack.Card('C9')])
    assert hand.total == 20
    hand.addCard(blackjack.Card('D5'))
    assert hand.total == 15
