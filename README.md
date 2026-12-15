# <img src="./assets/sprites/cards.png" alt="table" width="60px"> MatFyz Blackjack
![Last Commit](https://img.shields.io/github/last-commit/marmatakis/MatFyz-Blackjack?style=flat-square)
![Repo Size](https://img.shields.io/github/repo-size/marmatakis/MatFyz-Blackjack?style=flat-square)
![Top Language](https://img.shields.io/github/languages/top/marmatakis/MatFyz-Blackjack?style=flat-square)
![License](https://img.shields.io/github/license/marmatakis/MatFyz-Blackjack?style=flat-square)


A **Pygame** implementation of the classic card game **Blackjack**. It uses custom-made assets in the style of [MatFyz](https://www.mff.cuni.cz/en). 

It features a **square playing window** with moving cards, chips, interactive buttons, card flipping, basic sounds, some background music, and **a bankroll with a statistics menu** to view balance history (after all, we are MatFyz students, we should go positive after playing blackjack and therefore we should track everything, right?).

The **Jack**, **Queen** and **King** cards are portraits of 3 lecturers at the faculty (though I will not list their names here, good job if you recognize them).

---
<br>

<img src="./assets/screenshots/preview.gif" alt="table" style="border-radius: 10px" width="400">

<br>

<img src="./assets/sprites/cards/SK.png" width="50"><img src="./assets/sprites/cards/DQ.png" width="50"><img src="./assets/sprites/cards/CJ.png" width="50">

<img src="./assets/sprites/chips/green.png" width="50"><img src="./assets/sprites/chips/blue.png" width="50"><img src="./assets/sprites/chips/yellow.png" width="50"><img src="./assets/sprites/chips/red.png" width="50">

## User Documentation

**The goal of the game** is to get as close but not over 21 total in your cards. You can get one extra card **(hit)** or choose not to **(stand)**. If you go over 21, you lose the round. Cards 2-10 count as face value, while cards J, Q and K count as 10. Aces count as either 1 or 11, depending on whether or not counting as 11 overflows the 21 limit. The dealer has the same options except the dealer's **1st card is hidden** and only revealed after the player has chosen to stand. **The dealer must always hit on 16 or lower and stand on 17 or higher**. *If the dealer busts or your total is higher than the dealer's, you win the round and recieve double your bet.*

You can control the game by either following the on-screen buttons or pressing the following hotkeys:

```H``` for main action (e.g. hitting, placing bet, starting new round)<br>
```S``` to stand<br>
```V``` optionally to take a screenshot (only really possible for running via source code - stored in files)

Once a round has started, **4 chips appear** on the screen - **click one of them to select this round's bet**, cards will be automatically dealt and the chip you selected will move to the betting table. If you run out of bankroll (your balance), the game will automatically reset it to 1000$ (obviously this is not what happens in reality, this is just a game)

You can view the statistics chart of your in-game balance by pressing the <img src="./assets/sprites/buttons/stats.png" width="25"> (STATS) button when not currently in a round.



## Run the game

You can install the ready-to-go [Windows Release](https://github.com/marmatakis/MatFyz-Blackjack/releases/tag/Windows) or the experimental (untested) [Linux](https://github.com/marmatakis/MatFyz-Blackjack/releases/tag/Linuxs) or [Mac](https://github.com/marmatakis/MatFyz-Blackjack/releases/tag/Mac) versions and simply open the game, or


In case you want to instead run the game through the Python source code (you will need pip and Python installed):
```
pip install pygame matplotlib numpy scipy
python main.py
```

## Developer Documentation 
### Libraries used:
![Pygame](https://img.shields.io/badge/Pygame-2E8B57?style=flat-square&logo=python&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-11557C?style=flat-square&logo=plotly&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white)
![SciPy](https://img.shields.io/badge/SciPy-8CAAE6?style=flat-square&logo=scipy&logoColor=white)

The game uses a type of **Model-View architecture** paired with a slight overlap using turn states, animation & delay states and a non-blocking timestamp. The Model cannot really 100% in theory work without the View, however it can be trivially modified to be independent. For a **terminal version of the game**, see [Commit 617f719](https://github.com/marmatakis/MatFyz-Blackjack/commit/617f719d5918a7c3f06846d4b34ae9a27929aa29) (~300 lines of code compared to current ~1300).


### File architecture:
- **main.py** - the main file
- **~/MatFyz-BlackJack/stats.json** - storage of the statistics data & bankroll
- **/assets**
    - /sprites - *all sprites displayed in the interface*
        - /buttons - *images of buttons*
        - /cards - *images of cards*
        - /chips - *images of the chips*
    - /sounds - *music and sounds*
    - /fonts - *fonts used in the interface*
    - /screenshots - *deprecated, used for README images*
- **test_blackjack.py** - *contains the unit tests with pytest to test game functionality*
- /.github/workflows - *contains 2 workflows for build files for GitHub actions*
---
### View (interface) classes:
- <img src="./assets/sprites/table.jpg" width="20"> **UI** - all things visual
    - <img src="./assets/sprites/chips/green.png" width="20"> **Chip** - the visual representation of a betting amount (chips don't exist in the Model, purely visual)
        - update() - update chip's position & render it on screen
        - setTarget() - set chip's position target for animation
    - <img src="./assets/sprites/chips/yellow.png" width="20"><img src="./assets/sprites/chips/blue.png" width="20"><img src="./assets/sprites/chips/green.png" width="20"><img src="./assets/sprites/chips/red.png" width="20"> **Chips** - multiple **Chip**s
        - **moveToDeck()** - move the betting chips on screen for betting
        - **hideChips()** - move betting chips off screen
        - moveToDealer() - lose the chip you bet to the dealer
        - moveToPlayer() - move won chip to the player
        - **setChip()** - set the current chip on the table to a new one with animation
    - <img src="./assets/sprites/cards/CK.png" width="15"> **Card** - visual representation of a card
        - setTarget() - set card's position target for animation
        - setImg() - update the card's image (for flipping card)
    - <img src="./assets/sprites/cards/CK.png" width="15"> <img src="./assets/sprites/cards/DQ.png" width="15"> **Cards** - a collection of **Card**s
        - *playerPositions* & *dealerPositions* - a collection of pre-calculated positions of cards that slowly move left
        - **update()** - *magically* adds extra cards without creating new **Card** instances or removes all if needed
        - **addPlayerCards()** and **addDealerCards()** - add cards that have not been allocated instances to the shoe
    - <img src="./assets/sprites/cards/back_red.png" width="15"> **Shoe** - visual representation of the shoe at the top right, though no function - just 5 cards for visual appeal
    - <img src="./assets/sprites/buttons/stats.png" width="40"> **Button** - button image class with click events & hover effects on key press
        - flash() - change the button's brightness temporarily for effect
    - <img src="./assets/sprites/stats.png" width="15"> Chart - the matplotlib graph with its endless settings
    - **render**() - the main render function of the UI in the game that triggers each class's render function based on specific status conditions
- **Sounds** - handles and stores sounds
    - **deal()**, **flip()**, **victory()** and others - plays the corresponding sound
- **Texts** - stores texts in the UI
    - **Fonts** - stores different fonts
    - **Text** - one singular text
    - calcTotal() - calculates the visible total vs the real total (dealer hidden card)
---
### Game logic classes:
- **Card** - card representation in memory
- **Hand** - a hand containing multiple **Card**s
    - setTotal() - calculate the value of all cards with aces rule
    - addCard() - add a card to the hand
    - revealCard() - reveal the dealer hidden card
- **Deck** - a collection of all possible **Card**s (52)
- **Shoe** - virtual shoe consisting of multiple **Deck**s
    - dealCard() - remove 1st card from the Shoe and return it
    - shuffle() - shuffles the shoe
- **Game** - the Model of the Model-View
    - **run()** - the main game loop, handles events like key presses or turn states
    - **checkGameStatus()** - constantly checks for finish condition
    - payoutWinnings() - pays the player out in case he/she wins
    - handleHit() - determines what action to execute on main action (e.g. hitting, placing bet, starting new round)
    - playerTurn() - starts the player's turn and deals cards
    - finishRound() - finishes the round
    - recordBalance() - saves the balances to the save json file

---
### Game tests:

The source code features the following 3 tests:
- **testGameFps()** - tests the game's FPS through a period of 30s, you must play the game for more accurate results
- **testHitSpam()** - tests the game repeatedly spamming the main action (same as pressing ```H``` on the keyboard repeatedly) tp test whether the game will give extra cards or lose track of some
- **testHandTotal()** - tests the basic rule of aces counting as 1 or 11 depending on the total


You can find the tests in the **test_blackjack.py** file in the main directory. Start the tests by running the following in the directory:
```
pip install pytest
pytest
```

---
This project is under an **MIT license** so anyone is welcome to modify the game to the way of their liking, though credit is appreciated.

© Nikitas Marmatakis, 2026 @ Faculty of Mathematics & Physics, Charles University in Prague, Czech Republic.

**Contact**: marmatakis@outlook.com