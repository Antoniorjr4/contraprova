; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x33 (* 65 gain)))
 (= ?x33 65)))
(assert
 (let ((?x11 (* 177 gain)))
 (= ?x11 177)))
(assert
 (let ((?x59 (* 131 gain)))
 (= ?x59 131)))
(assert
 (or (and (distinct (* 65 gain) 65) true) (and (distinct (* 111 gain) 111) true) (and (distinct (* 177 gain) 177) true) (and (distinct (* 261 gain) 261) true) (and (distinct (* 89 gain) 89) true) (and (distinct (* 131 gain) 131) true)))
(check-sat)
