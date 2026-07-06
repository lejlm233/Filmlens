from kivy.clock import mainthread
from kivy.lang import Builder
from kivy.uix.modalview import ModalView
from kivy.properties import BooleanProperty
from .webview import WebviewClass

Builder.load_file("View/WebViewSimple/webview_modal.kv")


class WebviewModal(WebviewClass, ModalView):
    webview_box = BooleanProperty(False)

    def __init__(self, **kwargs):
        super(WebviewModal, self).__init__(**kwargs)

    @mainthread
    def on_open(self):
        if not self.webview_box:
            x_pos = self.ids.webview_size.x
            y_pos = (
                self.ids.search_bar.height
                + self.ids.search_bar.parent.padding[0]
                + self.ids.search_bar.parent.spacing
            )
            self.webview_size = [
                self.ids.webview_size.width,
                self.ids.webview_size.height,
                x_pos,
                y_pos,
            ]
            self.webview_box = True
        self.webview_open()

    @mainthread
    def on_dismiss(self):
        self.webview_close()

    @mainthread
    def on_should_override_url_loading(self, _, obj):
        """
        usage of on_should_override_url_loading from :
            -> WebviewClass.should_override_url_loading : ObjectProperty()
        refer to :
            webview.py > class CallbackWrapper(PythonJavaClass) > shouldOverrideUrlLoading method
        """
