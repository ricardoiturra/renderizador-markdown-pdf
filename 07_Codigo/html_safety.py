"""Retira contenido activo y bloquea cargas automaticas en HTML exportado."""
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit

CSP = "default-src 'none'; img-src data:; style-src 'unsafe-inline'; font-src data:; script-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"


class PassiveHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.output = []
        self.blocked = []

    def handle_starttag(self, tag, attrs):
        if tag in {'script', 'iframe', 'object', 'embed', 'form'}:
            if tag != 'embed':
                self.blocked.append(tag)
            return
        if self.blocked or tag in {'base', 'link', 'meta', 'input', 'button'}:
            return
        safe = []
        for key, value in attrs:
            if key.startswith('on') or key in {'srcdoc', 'action', 'formaction'}:
                continue
            if value is not None and key in {'href', 'src', 'xlink:href', 'poster', 'background'}:
                scheme = urlsplit(value.strip()).scheme.lower()
                if key != 'href' and not value.startswith(('data:image/', '#')):
                    continue
                if key == 'href' and scheme not in {'', 'https', 'http', 'mailto'}:
                    continue
            safe.append(key if value is None else f'{key}="{escape(value, quote=True)}"')
        self.output.append('<' + tag + (' ' + ' '.join(safe) if safe else '') + '>')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if self.blocked:
            if tag == self.blocked[-1]:
                self.blocked.pop()
            return
        if tag not in {'base', 'link', 'meta', 'input', 'button', 'embed'}:
            self.output.append('</' + tag + '>')

    def handle_data(self, data):
        if not self.blocked:
            self.output.append(data)

    def handle_entityref(self, name):
        if not self.blocked:
            self.output.append('&' + name + ';')

    def handle_charref(self, name):
        if not self.blocked:
            self.output.append('&#' + name + ';')


def passive_html(text):
    parser = PassiveHTML()
    parser.feed(text)
    result = ''.join(parser.output)
    policy = '<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="' + escape(CSP, quote=True) + '">'
    return result.replace('<head>', '<head>' + policy, 1)
