import xml.etree.ElementTree as ET


def create_marker(marker_time, comment="", name="", out_value="-1") -> ET.Element:
    """
    Membuat elemen <marker> dengan properti in, out, comment, dan name.
    """
    marker_elem = ET.Element("marker")
    ET.SubElement(marker_elem, "comment").text = comment
    ET.SubElement(marker_elem, "name").text = name
    ET.SubElement(marker_elem, "in").text = str(marker_time)
    ET.SubElement(marker_elem, "out").text = str(out_value)
    return marker_elem
