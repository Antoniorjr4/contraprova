; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x49 (* 65 gain)))
 (= ?x49 65)))
(assert
 (let ((?x56 (* 177 gain)))
 (= ?x56 177)))
(assert
 (let ((?x34 (* 131 gain)))
 (= ?x34 131)))
(assert
 (or (and (distinct (* 65 gain) 65) true) (and (distinct (* 111 gain) 111) true) (and (distinct (* 177 gain) 177) true) (and (distinct (* 261 gain) 261) true) (and (distinct (* 89 gain) 89) true) (and (distinct (* 131 gain) 131) true)))
(check-sat)
