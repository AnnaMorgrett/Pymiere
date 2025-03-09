import xml.etree.ElementTree as ET

def create_marker(marker_time, comment='', name='', out_value='-1'):
    """
    Membuat elemen marker XML dengan struktur:
    
    <marker>
        <comment>{comment}</comment>
        <name>{name}</name>
        <in>{marker_time}</in>
        <out>{out_value}</out>
    </marker>
    
    Parameter:
        marker_time: nilai marker (misalnya frame index).
        comment: (opsional) komentar untuk marker.
        name: (opsional) nama marker.
        out_value: (opsional) nilai untuk elemen <out>; default '-1'.
        
    Mengembalikan:
        Elemen XML marker.
    """
    marker_elem = ET.Element("marker")
    ET.SubElement(marker_elem, "comment").text = comment
    ET.SubElement(marker_elem, "name").text = name
    ET.SubElement(marker_elem, "in").text = str(marker_time)
    ET.SubElement(marker_elem, "out").text = out_value
    return marker_elem
