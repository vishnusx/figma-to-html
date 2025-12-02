class HTMLBuilder:

    def build(self, node):
        node_type = node["type"]

        if node_type == "container":
            return self._container(node)

        if node_type == "rectangle":
            return f'<div class="node-{node["id"]}"></div>'

        if node_type == "text":
            return f'<p class="node-{node["id"]}">{node["characters"]}</p>'

        return ""

    def _container(self, node):
        children_html = "\n".join(self.build(child) for child in node["children"])
        return f'''
<div class="node-{node["id"]}">
    {children_html}
</div>
'''
