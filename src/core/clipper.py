from core.coordinate import Coordinate


class Clipper:
    def cohen_sutherland(self, coords) -> list[Coordinate]:
        p1, p2 = coords

        rc1 = self.__calculate_rc(p1)
        rc2 = self.__calculate_rc(p2)

        while True:
            if (rc1 | rc2) == 0b0000:
                return [p1, p2]

            if (rc1 & rc2) != 0b0000:
                return []

            if rc1 != 0b0000:
                rc = rc1
                p = p1
            else:
                rc = rc2
                p = p2

            if rc & 0b0001:
                t = (-1 - p.x) / (p2.x - p1.x)
                y = (p2.y - p1.y) * t + p.y
                z = (p2.z - p1.z) * t + p.z
                x = -1

            elif rc & 0b0010:
                t = (1 - p.x) / (p2.x - p1.x)
                y = (p2.y - p1.y) * t + p.y
                z = (p2.z - p1.z) * t + p.z
                x = 1

            elif rc & 0b1000:
                t = (1 - p.y) / (p2.y - p1.y)
                x = p.x + (p2.x - p1.x) * t
                z = p.z + (p2.z - p1.z) * t
                y = 1

            elif rc & 0b0100:
                t = (-1 - p.y) / (p2.y - p1.y)
                x = p.x + (p2.x - p1.x) * t
                z = p.z + (p2.z - p1.z) * t
                y = -1

            intersection = Coordinate(x, y, z)

            if rc == rc1:
                p1 = intersection
                rc1 = self.__calculate_rc(p1)
            else:
                p2 = intersection
                rc2 = self.__calculate_rc(p2)

    def __calculate_rc(self, coord: Coordinate):
        rc = 0b0000

        if coord.x < -1:
            rc += 0b0001

        if coord.x > 1:
            rc += 0b0010

        if coord.y < -1:
            rc += 0b0100

        if coord.y > 1:
            rc += 0b1000

        return rc
