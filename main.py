"""启动函数显示器。"""
import sys

from function_displayer.app import Window, create_app


if __name__ == '__main__':
    application = create_app()
    window = Window()
    window.show()
    sys.exit(application.exec_())
