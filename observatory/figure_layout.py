"""Deterministic, token-driven SVG for Knowledge Experience.

Figure IR is immutable. Nodes keep their declared grid cells; paths, label
positions, and chart scale are presentation geometry. When a graph cannot be
routed without overlapping content, render the complete typed relation list
rather than silently hiding an edge or changing its meaning.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from html import escape
from itertools import product
from math import ceil
from unicodedata import category, east_asian_width

ROLE_LABELS = {
    "observation": "観測", "knowledge": "知識", "insight": "考察",
    "hypothesis": "仮説", "opportunity": "行動案", "risk": "リスク",
}
RELATION_LABELS = {
    "information-flow": "情報の流れ", "command-flow": "命令の流れ",
    "physical-effect": "物理効果", "feedback": "フィードバック",
    "dependency": "依存", "causal": "因果", "correlation": "相関",
    "sequence": "順序", "association": "関連", "comparison": "比較",
}
UNDIRECTED = {"correlation", "association", "comparison"}
DASHED = {"feedback", "correlation", "association"}


def esc(value):
    return escape(str(value), quote=True)


def num(value):
    return f"{value:.3f}".rstrip("0").rstrip(".")


def estimate(text, size):
    """Conservative logical width; browser QA checks actual font bounds."""
    return sum(size * (0 if category(c) in {"Mn", "Me", "Cf"} else
                       1.05 if east_asian_width(c) in {"W", "F", "A"} else
                       .95 if c in "MW@%&" else .72 if c.isascii() else 1.05)
               for c in text)


def wrap_label(text, width, size):
    # Preserve all characters (including punctuation and spaces). Prefer a
    # previous word boundary for Latin words; CJK can wrap between characters.
    lines = []
    line = ""
    for char in text:
        if line and estimate(line + char, size) > width:
            split = max(line.rfind(" "), line.rfind("-"), line.rfind("/"))
            if split >= len(line) // 2 and char.isascii() and not char.isspace():
                lines.append(line[:split + 1])
                line = line[split + 1:]
            else:
                lines.append(line)
                line = ""
        line += char
    lines.append(line)
    return lines


def text(lines, x, top, size, color, *, anchor="start", weight=400, line=None):
    line = line or size * 1.5
    return (f'<text x="{num(x)}" y="{num(top + size)}" text-anchor="{anchor}" '
            f'font-size="{num(size)}" font-weight="{num(weight)}" fill="{esc(color)}">'
            + "".join(f'<tspan x="{num(x)}" dy="{num(0 if i == 0 else line)}">{esc(t)}</tspan>'
                      for i, t in enumerate(lines)) + "</text>")


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    def expanded(self, gap):
        return Box(self.x-gap, self.y-gap, self.w+2*gap, self.h+2*gap)

    def overlaps(self, other):
        return (self.x < other.right and other.x < self.right and
                self.y < other.bottom and other.y < self.bottom)

    def inside(self, outer):
        return (self.x >= outer.x and self.y >= outer.y and
                self.right <= outer.right and self.bottom <= outer.bottom)


def rectangle(box, fill, *, stroke=None, radius=0, stroke_width=1.5, extra=""):
    border = f' stroke="{esc(stroke)}" stroke-width="{num(stroke_width)}"' if stroke else ""
    return (f'<rect x="{num(box.x)}" y="{num(box.y)}" width="{num(box.w)}" height="{num(box.h)}" '
            f'rx="{num(radius)}" fill="{esc(fill)}"{border}{extra}/>')


def hits(a, b, box):
    # All routes are orthogonal. Touching the exterior boundary is allowed.
    if a[0] == b[0]:
        return box.x < a[0] < box.right and min(a[1], b[1]) < box.bottom and max(a[1], b[1]) > box.y
    if a[1] == b[1]:
        return box.y < a[1] < box.bottom and min(a[0], b[0]) < box.right and max(a[0], b[0]) > box.x
    raise ValueError("non-orthogonal route")


def segments(points):
    return list(zip(points, points[1:]))


def simplify(points):
    result = []
    for point in points:
        if result and point == result[-1]:
            continue
        if len(result) >= 2:
            a, b = result[-2:]
            if a[0] == b[0] == point[0] or a[1] == b[1] == point[1]:
                # A reversal is a retraced edge, not a meaningful bend.
                if (b[0]-a[0])*(point[0]-b[0]) + (b[1]-a[1])*(point[1]-b[1]) < 0:
                    return None
                result.pop()
        result.append(point)
    return result if len(result) >= 2 and len(set(result)) == len(result) else None


def ports(box, clearance):
    return [
        ((box.right, box.cy), (box.right+clearance, box.cy)),
        ((box.x, box.cy), (box.x-clearance, box.cy)),
        ((box.cx, box.bottom), (box.cx, box.bottom+clearance)),
        ((box.cx, box.y), (box.cx, box.y-clearance)),
    ]


def crossings(a, b, c, d):
    """Return (collinear overlap, transverse crossing)."""
    av, cv = a[0] == b[0], c[0] == d[0]
    if av == cv:
        k, axis = (0, 1) if av else (1, 0)
        overlap = a[k] == c[k] and max(min(a[axis], b[axis]), min(c[axis], d[axis])) < min(max(a[axis], b[axis]), max(c[axis], d[axis]))
        return bool(overlap), False
    if not av:
        a, b, c, d = c, d, a, b
    cross = min(c[0], d[0]) <= a[0] <= max(c[0], d[0]) and min(a[1], b[1]) <= c[1] <= max(a[1], b[1])
    return False, bool(cross and not ({a, b} & {c, d}))


def route_candidates(source, target, x_lanes, y_lanes, clearance):
    seen = set()
    for (start, a), (end, b) in product(ports(source, clearance), ports(target, clearance)):
        middle = [[(a[0], b[1])], [(b[0], a[1])]]
        middle.extend([(x, a[1]), (x, b[1])] for x in x_lanes)
        middle.extend([(a[0], y), (b[0], y)] for y in y_lanes)
        for x, y in product(x_lanes, y_lanes):
            middle.append([(x, a[1]), (x, y), (b[0], y)])
            middle.append([(a[0], y), (x, y), (x, b[1])])
        for way in middle:
            points = simplify([start, a, *way, b, end])
            if points and tuple(points) not in seen:
                seen.add(tuple(points))
                yield points


def label_positions(points, w, h, gap):
    # Place directly alongside the longest useful segments, never on top of
    # the line or arrowhead. Try both sides before changing the route.
    ordered = sorted(segments(points), key=lambda s: abs(s[1][0]-s[0][0])+abs(s[1][1]-s[0][1]), reverse=True)
    for a, b in ordered:
        mx, my = (a[0]+b[0])/2, (a[1]+b[1])/2
        if a[1] == b[1]:
            if abs(a[0]-b[0]) >= w/2:
                yield Box(mx-w/2, my-h-gap, w, h)
                yield Box(mx-w/2, my+gap, w, h)
        elif abs(a[1]-b[1]) >= h/2:
            yield Box(mx+gap, my-h/2, w, h)
            yield Box(mx-w-gap, my-h/2, w, h)


class Layout:
    def __init__(self, style):
        self.style = style
        self.g = style["geometry"]
        self.ink = style["ink"]
        self.edge = style["edge"]
        self.surface = style["surface"]
        self.border = style["border"]
        self.margin = self.g["outer_padding_px"]
        self.pad = self.g["node_padding_px"]
        self.small = style["type"]["figure_label"]["size_px"]
        self.label = style["type"]["figure_content"]["size_px"]
        self.value = style["type"]["figure_value"]["size_px"]
        self.line = self.label * style["type"]["figure_content"]["line_height"]
        self.small_line = self.small * style["type"]["figure_label"]["line_height"]
        self.stroke = self.g["stroke_px"]
        self.radius = self.g["node_radius_px"]

    def svg(self, record, width, height, parts, layout):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(record["message"])}" '
                f'viewBox="0 0 {num(width)} {num(height)}" width="{num(width)}" height="{num(height)}" '
                f'font-family="{esc(self.style["font"])}" data-layout="{layout}">'
                f'<title>{esc(record["title"])}</title><desc>{esc(record["message"])}</desc>'
                + rectangle(Box(0, 0, width, height), self.surface) + "".join(parts) + "</svg>")

    def edge_lines(self, edge):
        relation = RELATION_LABELS[edge["relation"]]
        label = edge["label"]
        lines = wrap_label(label, self.g["edge_label_max_width_px"]-2*self.g["edge_label_padding_px"], self.label) if label else []
        # A typed relation is never inferred from label text. Do not repeat an
        # identical label; otherwise show the actual type as a subordinate line.
        return lines, [] if label == relation else wrap_label(relation, self.g["edge_label_max_width_px"]-2*self.g["edge_label_padding_px"], self.small)

    def marker(self):
        arrow = self.g["arrow_length_px"]
        return (f'<defs><marker id="arrow" markerUnits="userSpaceOnUse" markerWidth="{num(arrow)}" '
                f'markerHeight="{num(arrow)}" refX="{num(arrow)}" refY="{num(arrow/2)}" orient="auto">'
                f'<path d="M0 0 L{num(arrow)} {num(arrow/2)} L0 {num(arrow)} Z" fill="{esc(self.edge)}"/>'
                '</marker></defs>')

    def edge_path(self, edge, points):
        path = "M" + " L".join(f"{num(x)} {num(y)}" for x,y in points)
        dash = ' stroke-dasharray="6 4"' if edge["relation"] in DASHED else ""
        arrow = "" if edge["relation"] in UNDIRECTED else ' marker-end="url(#arrow)"'
        return (f'<path data-part="edge" data-relation="{esc(edge["relation"])}" d="{path}" '
                f'fill="none" stroke="{esc(self.edge)}" stroke-width="{num(self.stroke)}" '
                f'stroke-linecap="round" stroke-linejoin="round"{dash}{arrow}/>')

    def edge_label(self, box, lines, types):
        top = box.y + self.g["edge_label_padding_px"]
        result = ['<g data-part="edge-label">', rectangle(box, self.surface, radius=self.radius)]
        if lines:
            result.append(text(lines, box.cx, top, self.label, self.ink, anchor="middle", line=self.line))
            top += len(lines)*self.line
        if types:
            result.append(text(types, box.cx, top, self.small, self.edge, anchor="middle", line=self.small_line))
        result.append("</g>")
        return "".join(result)

    def node(self, node, box, lines):
        role = node["role"]
        content_h = self.small_line + len(lines)*self.line
        top = box.cy-content_h/2
        dash = ' stroke-dasharray="6 4"' if role == "hypothesis" else ""
        return ('<g data-part="node">'
                + rectangle(box, self.style["tints"][role], stroke=self.style["roles"][role],
                            radius=self.radius, stroke_width=self.stroke, extra=dash)
                + text([ROLE_LABELS[role]], box.cx, top, self.small, self.ink, anchor="middle", line=self.small_line)
                + text(lines, box.cx, top+self.small_line, self.label, self.ink, anchor="middle", weight=600, line=self.line)
                + "</g>")

    def graph(self, record):
        nodes = record["nodes"]
        edges = record.get("edges", [])
        bw = self.g["graph_node_width_px"]
        gx, gy = self.g["graph_column_gap_px"], self.g["graph_row_gap_px"]
        lines = {n["id"]: wrap_label(n["label"], bw-2*self.pad, self.label) for n in nodes}
        cols, rows = max(n["column"] for n in nodes)+1, max(n["row"] for n in nodes)+1
        # Row heights grow with wrapped labels; grid row/column meaning remains.
        heights = [max([2*self.pad+self.small_line+len(lines[n["id"]])*self.line
                        for n in nodes if n["row"] == row] or [2*self.pad+self.small_line+self.line]) for row in range(rows)]
        ys = [self.margin]
        for height in heights[:-1]:
            ys.append(ys[-1]+height+gy)
        width = 2*self.margin + cols*bw + (cols-1)*gx
        height = ys[-1] + heights[-1] + self.margin
        boxes = {n["id"]: Box(self.margin+n["column"]*(bw+gx), ys[n["row"]], bw, heights[n["row"]]) for n in nodes}
        x_lanes = [self.margin/2, width-self.margin/2] + [self.margin+i*(bw+gx)+bw+gx/2 for i in range(cols-1)]
        y_lanes = [self.margin/2, height-self.margin/2] + [ys[i]+heights[i]+gy/2 for i in range(rows-1)]
        canvas = Box(0,0,width,height)
        clearance = self.g["edge_clearance_px"]
        label_pad = self.g["edge_label_padding_px"]
        node_boxes = list(boxes.values())
        used_segments, used_labels, paths, labels = [], [], [], []
        for edge in edges:
            source, target = boxes[edge["from"]], boxes[edge["to"]]
            main, types = self.edge_lines(edge)
            lw = max([estimate(t,self.label) for t in main]+[estimate(t,self.small) for t in types]+[self.label])+2*label_pad
            lh = len(main)*self.line+len(types)*self.small_line+2*label_pad
            obstacles = [b if b in (source,target) else b.expanded(clearance/2) for b in node_boxes]
            # Include already placed labels in routing; prefer shorter, fewer
            # turns, uncrossed routes. Do not merge or overlap distinct edges.
            obstacles.extend(b.expanded(2) for b in used_labels)
            best = None
            for points in route_candidates(source,target,x_lanes,y_lanes,clearance):
                segs = segments(points)
                if any(hits(a,b,box) for a,b in segs for box in obstacles):
                    continue
                crosses = [crossings(a,b,c,d) for a,b in segs for c,d in used_segments]
                if any(overlap for overlap,_ in crosses):
                    continue
                score = sum(abs(a[0]-b[0])+abs(a[1]-b[1]) for a,b in segs) + 24*(len(segs)-1) + 160*sum(c for _,c in crosses)
                if best is not None and score >= best[0]:
                    continue
                for candidate in label_positions(points,lw,lh,label_pad/2):
                    if not candidate.inside(canvas):
                        continue
                    if any(candidate.expanded(2).overlaps(b) for b in node_boxes+used_labels):
                        continue
                    if any(hits(a,b,candidate.expanded(1)) for a,b in segs+used_segments):
                        continue
                    best = score, points, candidate
                    break
            if best is None:
                return self.relation_list(record)
            _, points, box = best
            used_segments.extend(segments(points))
            used_labels.append(box)
            paths.append(self.edge_path(edge, points))
            labels.append(self.edge_label(box, main, types))
        parts = [self.marker(),*paths,*labels]
        parts.extend(self.node(n,boxes[n["id"]],lines[n["id"]]) for n in nodes)
        return self.svg(record,width,height,parts,"graph")

    def relation_list(self, record):
        """Legible lossless fallback for congested graphs; no false geometry."""
        width = self.g["nominal_canvas_width_px"]
        x, y = self.margin, self.margin
        inner = width-2*x
        parts = [text(["構成要素"],x,y,self.value,self.ink,weight=600)]
        y += self.value*1.5+self.pad
        for node in sorted(record["nodes"],key=lambda n:(n["row"],n["column"])):
            role = ROLE_LABELS[node["role"]]
            lines = wrap_label(node["label"],inner-2*self.pad,self.label)
            h = self.small_line+len(lines)*self.line+2*self.pad
            parts.append(self.node(node,Box(x,y,inner,h),lines))
            y += h+self.pad/2
        if record.get("edges"):
            y += self.pad
            parts.append(text(["関係一覧"],x,y,self.value,self.ink,weight=600))
            y += self.value*1.5+self.pad
        names = {n["id"]:n["label"] for n in record["nodes"]}
        for edge in record.get("edges",[]):
            mark = " — " if edge["relation"] in UNDIRECTED else " → "
            rows = wrap_label(names[edge["from"]]+mark+names[edge["to"]],inner-2*self.pad,self.label)
            relation = RELATION_LABELS[edge["relation"]]
            label = edge["label"]
            notes = wrap_label(relation+("： "+label if label and label!=relation else ""),inner-2*self.pad,self.small)
            h = len(rows)*self.line+len(notes)*self.small_line+2*self.pad
            parts.extend(['<g data-part="relation-row" data-relation="'+esc(edge["relation"])+'">',
                          text(rows,x+self.pad,y+self.pad,self.label,self.ink,line=self.line),
                          text(notes,x+self.pad,y+self.pad+len(rows)*self.line,self.small,self.edge,line=self.small_line),
                          f'<path d="M{num(x)} {num(y+h)} H{num(width-x)}" stroke="{esc(self.border)}" stroke-width="{num(self.stroke)}"/>',
                          "</g>"])
            y += h
        return self.svg(record,width,y+self.margin,parts,"relationship-list")

    def chart(self, record):
        data = record["data"]
        values = [Decimal(str(d["value"])) for d in data]
        largest = max(values)
        if largest == 0:
            upper = Decimal(1)
        else:
            magnitude = Decimal(10) ** largest.adjusted()
            upper = next(f*magnitude for f in map(Decimal,("1","2","2.5","5","10")) if f*magnitude>=largest)
        def value_text(v):
            if v == 0:
                return "0"
            # Keep exact decimal digits; scientific notation only to bound
            # extremely small values. Do not round the source value.
            if v.adjusted() < -5:
                return format(v.normalize(),"E")
            return format(v,",f")
        values_text = [value_text(v) for v in values]
        ticks = [(Decimal(0),"0"),(upper/2,value_text(upper/2)),(upper,value_text(upper))]
        label_w = self.g["chart_label_width_px"]
        value_w = max(estimate(v,self.value) for v in values_text)+self.pad
        plot_w = max(self.g["chart_plot_min_width_px"], max(estimate(t,self.small) for _,t in ticks)*2+self.pad)
        plot_x = self.margin+label_w+self.pad
        value_x = plot_x+plot_w+self.pad+value_w
        width = max(value_x+self.margin, self.margin*2+estimate("単位："+record["unit"],self.label))
        row_labels = [wrap_label(d["label"],label_w,self.label) for d in data]
        bar_h = self.g["chart_bar_height_px"]
        gap = self.g["chart_row_gap_px"]
        top = self.margin+self.line+self.pad
        rows = [max(len(lines)*self.line,bar_h,self.value*1.5)+gap for lines in row_labels]
        bottom = top+sum(rows)-gap
        height = bottom+self.small_line+self.margin+self.pad
        parts = [text(["単位："+record["unit"]],self.margin,self.margin,self.label,self.ink)]
        for value,label in ticks:
            x = plot_x+plot_w*float(value/upper)
            color = self.edge if value==0 else self.border
            parts.append(f'<path data-part="axis" d="M{num(x)} {num(top-self.pad/2)} V{num(bottom+self.pad/2)}" stroke="{esc(color)}" stroke-width="{num(self.stroke)}"/>')
            parts.append(text([label],x,bottom+self.pad,self.small,self.ink,anchor="middle",line=self.small_line))
        y = top
        for d,v,display,lines,row_h in zip(data,values,values_text,row_labels,rows):
            h = row_h-gap
            cy = y+h/2
            parts.append('<g data-part="chart-row">')
            parts.append(text(lines,self.margin,cy-len(lines)*self.line/2,self.label,self.ink,line=self.line))
            parts.append(rectangle(Box(plot_x,cy-bar_h/2,plot_w*float(v/upper),bar_h),self.style["bar"],extra=' data-part="bar"'))
            parts.append(text([display],value_x,cy-self.value*.75,self.value,self.ink,anchor="end",weight=600,line=self.value*1.5))
            parts.append('</g>')
            y += row_h
        return self.svg(record,width,height,parts,"quantitative")


def render_readable_figure(record, style):
    layout = Layout(style)
    return layout.chart(record) if record["figure_kind"] == "quantitative" else layout.graph(record)
