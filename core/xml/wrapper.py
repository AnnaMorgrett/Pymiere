import xml.etree.ElementTree as ET
from xml.dom import minidom

def create_wrapper() -> ET.Element:
    """
    Create the root <xmeml> element with the appropriate version.
    """
    return ET.Element("xmeml", version="4")

def prettify(elem: ET.Element) -> str:
    """
    Return a pretty-formatted XML string with indentation.
    """
    rough_string = ET.tostring(elem, 'utf-8')
    reparsed = minidom.parseString(rough_string)
    pretty_xml = reparsed.toprettyxml(indent="    ", encoding="UTF-8").decode("UTF-8")
    # Remove header from minidom and add XML header and DOCTYPE
    lines = [line for line in pretty_xml.splitlines() if not line.startswith("<?xml")]
    doctype = '<!DOCTYPE xmeml>'
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + doctype + "\n" + "\n".join(lines)
