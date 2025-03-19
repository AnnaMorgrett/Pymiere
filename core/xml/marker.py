import xml.etree.ElementTree as ET


def create_marker(marker_time, comment="", name="", out_value="-1") -> ET.Element:
    marker_elem = ET.Element("marker")
    marker_elem_comment = ET.SubElement(marker_elem, "comment")
    marker_elem_comment.text = comment
    marker_elem_name = ET.SubElement(marker_elem, "name")
    marker_elem_name.text = name
    marker_elem_in = ET.SubElement(marker_elem, "in")
    marker_elem_in.text = str(marker_time)
    marker_elem_out = ET.SubElement(marker_elem, "out")
    marker_elem_out.text = str(out_value)
    return marker_elem
