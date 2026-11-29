# Records `make install` on a fresh clone for the README overview video (docs/video/README.md).
# Run from the fresh clone with COMPOSE_PROJECT_NAME set: vhs install.tape
Output install.mp4
Require make
Set Shell "bash"
Set FontFamily "Menlo"
Set FontSize 17
Set Width 1600
Set Height 1000
Set Padding 28
Set TypingSpeed 70ms
Set Framerate 30
Set Theme { "name": "Felix", "background": "#0b1514", "foreground": "#e6ebe6", "cursor": "#f19d38", "selection": "#2a3b38", "black": "#0b1514", "red": "#f26629", "green": "#60d06f", "yellow": "#f19d38", "blue": "#5aa9e6", "magenta": "#c58af9", "cyan": "#5fd7d7", "white": "#e6ebe6", "brightBlack": "#5a6e69", "brightRed": "#f26629", "brightGreen": "#60d06f", "brightYellow": "#f19d38", "brightBlue": "#5aa9e6", "brightMagenta": "#c58af9", "brightCyan": "#5fd7d7", "brightWhite": "#ffffff" }

Hide
Type "export PS1='$ ' COLORTERM=truecolor && clear"
Enter
Show
Sleep 800ms
Type "make install"
Sleep 400ms
Enter
Wait+Screen@3m /NewsData.io API key/
Sleep 1.5s
Enter
Wait+Screen /Which model writes/
Sleep 1.5s
Enter
Wait+Screen /How often should it look/
Sleep 1.5s
Enter
Wait+Screen /Password for the Agent Studio/
Sleep 1s
Enter
Wait+Screen /Add the logs dashboard/
Sleep 1s
Enter
Wait+Screen@15m /checks PASS/
Sleep 8s
Type "n"
Enter
Sleep 2s
